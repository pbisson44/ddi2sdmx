"""Talk to an SDMX registry: read what it has, and submit new structures.

Two registries are supported:

``fmr`` — Fusion Metadata Registry
    Reads with the SDMX REST API under ``{base}`` (usually
    ``https://host/ws/public/sdmxapi/rest``). Submits SDMX-ML 3.0 with
    ``POST https://host/ws/secure/sdmxapi/rest`` and an ``Action``
    header (``Append`` by default: never overwrites). Metadata reports
    go as SDMX-JSON to ``POST https://host/ws/secure/sdmx/v2/metadata``
    (FMR 11.6 and later; not yet checked against a live FMR). HTTP Basic
    auth (``DDI2SDMX_REGISTRY_USER`` / ``DDI2SDMX_REGISTRY_PASSWORD``) or
    a bearer token (``DDI2SDMX_REGISTRY_TOKEN``), which wins.

``dotstat`` — .Stat Suite (its NSI web service)
    Reads with the SDMX REST API under ``{base}`` (usually
    ``https://host/rest``). Submits SDMX-ML 2.1, the version its REST
    submission accepts, with ``POST {base}/structure`` and a bearer
    token (``DDI2SDMX_REGISTRY_TOKEN``) from the .Stat Suite's
    Keycloak. Metadata reports go as SDMX-CSV to its Transfer service
    (``POST {transfer}/3/import/sdmxFile``), with the same token.

Credentials come only from those environment variables, never from the
command line or a config file.

---

Communique avec un registre SDMX (Fusion Metadata Registry ou .Stat
Suite) : lit ce qu'il contient et y soumet de nouvelles structures. Les
identifiants viennent uniquement de variables d'environnement.
"""

from __future__ import annotations

import math
import os
import re
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any

from lxml import etree

from ddi2sdmx.exceptions import Ddi2SdmxError
from ddi2sdmx.transform.validate import parse_message

if TYPE_CHECKING:
    import httpx

    from ddi2sdmx.registry.diff import Artefact

__all__ = [
    "REGISTRY_TYPES",
    "DotStatRegistry",
    "FmrRegistry",
    "RegistryClient",
    "SubmitResult",
    "make_registry",
]

#: Accept header for reads: SDMX-ML 2.1 structures, which both
#: registries serve on their REST v1 API.
_ACCEPT_21 = "application/vnd.sdmx.structure+xml;version=2.1"
#: Asked for when a registry cannot give an artefact in SDMX-ML 2.1 (406).
_ACCEPT_30 = "application/vnd.sdmx.structure+xml;version=3.0.0"
_RETRIES = 3
#: The .Stat Transfer service's API version.
_TRANSFER_API = "3"
#: How a Transfer answer names the request it registered.
_REQUEST_ID = re.compile(r"\b(?:request|id|index)\b\D{0,4}(\d+)", re.IGNORECASE)


@dataclass(slots=True)
class SubmitResult:
    """What the registry said about a submission.

    Attributes:
        ok: ``True`` when every artefact was accepted.
        status_code: The HTTP status.
        messages: Status or error lines from the registry's answer.
        request_id: The request the .Stat Transfer service registered,
            to follow with its status; ``""`` otherwise.
    """

    ok: bool
    status_code: int
    messages: list[str] = field(default_factory=list)
    request_id: str = ""


class RegistryClient:
    """Common behaviour: reads over the SDMX REST API, with retries.

    Args:
        base_url: SDMX REST base URL for reads.
        submit_url: Where to POST structures; each registry type has a
            default derived from ``base_url``.
        token: Bearer token. Defaults to ``DDI2SDMX_REGISTRY_TOKEN``.
        user: Basic-auth user. Defaults to ``DDI2SDMX_REGISTRY_USER``.
        password: Basic-auth password. Defaults to
            ``DDI2SDMX_REGISTRY_PASSWORD``.
        transport: An ``httpx`` transport, for tests.
        timeout: Seconds before a request gives up.
    """

    #: Name used on the command line.
    kind = ""
    #: Output format the registry accepts for submissions.
    submit_format = "sdmx-ml-3.0"

    def __init__(
        self,
        base_url: str,
        submit_url: str | None = None,
        token: str | None = None,
        user: str | None = None,
        password: str | None = None,
        transport: httpx.BaseTransport | None = None,
        timeout: float = 60.0,
    ) -> None:
        """Talk to the registry whose SDMX REST base URL is ``base_url``."""
        self.base_url = base_url.rstrip("/")
        self.submit_url = submit_url or self._default_submit_url()
        self._token = token or os.environ.get("DDI2SDMX_REGISTRY_TOKEN") or None
        self._user = user or os.environ.get("DDI2SDMX_REGISTRY_USER") or None
        self._password = password or os.environ.get("DDI2SDMX_REGISTRY_PASSWORD")
        self._transport = transport
        self._timeout = timeout

    def _default_submit_url(self) -> str:
        raise NotImplementedError  # pragma: no cover - set by subclasses

    def _client(self) -> httpx.Client:
        try:
            import httpx
        except ImportError:
            raise Ddi2SdmxError(
                "Talking to a registry needs httpx: pip install 'ddi2sdmx[registry]'."
            ) from None
        transport = self._transport or httpx.HTTPTransport(retries=_RETRIES)
        return httpx.Client(
            transport=transport, timeout=self._timeout, follow_redirects=True
        )

    def _auth(self) -> Any:  # noqa: ANN401 - an httpx.Auth, imported lazily
        import httpx

        if self._token:
            return _bearer(self._token)
        if self._user and self._password:
            return httpx.BasicAuth(self._user, self._password)
        return None

    def check_credentials(self) -> None:
        """Make sure there is something to sign in with before sending.

        Raises:
            Ddi2SdmxError: If neither a token nor a user and password is set.

        ---

        Vérifie qu'il y a des identifiants avant d'envoyer.
        """
        if self._auth() is None:
            raise Ddi2SdmxError(
                "No registry credentials: set DDI2SDMX_REGISTRY_TOKEN, or "
                "DDI2SDMX_REGISTRY_USER and DDI2SDMX_REGISTRY_PASSWORD."
            )

    def fetch_structure(self, agency: str, dsd_id: str) -> bytes | None:
        """Return the latest version of a DSD with the artefacts around it.

        Uses ``GET {base}/datastructure/{agency}/{id}/latest?references=all``:
        the codelists and concepts it uses, and the Dataflows that use it.

        Returns:
            The SDMX-ML message, or ``None`` if the registry does not
            have that DSD.

        Raises:
            Ddi2SdmxError: If the registry cannot be reached or refuses.

        ---

        Retourne la dernière version d'une DSD et les artefacts qu'elle
        utilise, ou ``None`` si le registre ne l'a pas.
        """
        return self._get(
            f"{self.base_url}/datastructure/{agency}/{dsd_id}/latest",
            {"references": "all"},
        )

    def fetch_version(self, kind: str, agency: str, version: str) -> bytes | None:
        """Return every artefact of one type, agency and exact version.

        Uses ``GET {base}/{kind}/{agency}/all/{version}``, e.g.
        ``codelist/CA_STATCAN/all/2.0.0``. ``None`` if there are none.

        ---

        Retourne tous les artefacts d'un type, d'un organisme et d'une
        version exacte, ou ``None`` s'il n'y en a pas.
        """
        return self._get(f"{self.base_url}/{kind}/{agency}/all/{version}", {})

    def before_submit(
        self, data: bytes, new_dsd: bool, create_agency: bool, send: bool = True
    ) -> list[str]:
        """Checks before sending ``data``: never overwrite different content.

        A registry replaces an artefact sent again at the same version.
        That is refused here when the registry's copy differs from the one
        being sent, since it would change a published version in place.

        Args:
            data: The structure message to send.
            new_dsd: ``True`` when the registry does not have the DSD yet.
            create_agency: Add a missing agency (FMR only).
            send: ``False`` to check only: nothing is added to the registry.

        Returns:
            The agencies added to the registry, or that would be added
            when ``send`` is ``False``.

        Raises:
            Ddi2SdmxError: If an artefact would be overwritten.

        ---

        Vérifications avant l'envoi : ne jamais écraser un contenu
        différent publié sous la même version. Retourne les organismes
        ajoutés (ou qui le seraient, si ``send`` est ``False``).
        """
        self.check_overwrite(data)
        return []

    def held_copies(self, data: bytes) -> list[tuple[Artefact, Artefact | None]]:
        """Each artefact of ``data``, with the registry's copy at its version.

        Reads ``GET {base}/{kind}/{agency}/all/{version}`` once for each
        kind, agency and version in ``data``.

        Returns:
            ``(artefact, held)`` pairs, sorted; ``held`` is ``None`` when
            the registry has no artefact of that type, agency, ID and
            version.

        ---

        Chaque artefact de ``data``, avec la copie du registre à la même
        version (``None`` s'il n'en a pas).
        """
        from ddi2sdmx.registry.diff import Snapshot, snapshot

        held: dict[tuple[str, str, str], Snapshot] = {}
        pairs: list[tuple[Artefact, Artefact | None]] = []
        for art in sorted(snapshot(data).artefacts.values(), key=lambda a: a.key):
            where = (_KIND_PATHS[art.kind], art.agency, art.version)
            if where not in held:
                found = self.fetch_version(*where)
                held[where] = snapshot(found) if found else Snapshot()
            before = held[where].artefacts.get(art.key)
            same_version = before is not None and before.version == art.version
            pairs.append((art, before if same_version else None))
        return pairs

    def check_overwrite(
        self,
        data: bytes,
        why: str = "",
        pairs: list[tuple[Artefact, Artefact | None]] | None = None,
    ) -> None:
        """Refuse to send ``data`` if it would change a published version.

        A registry replaces an artefact sent again at the same version, so
        an artefact the registry holds at that version with different
        content is never sent.

        Args:
            data: The structure message to send.
            why: A sentence added to the error.
            pairs: :meth:`held_copies` of ``data``, if already read.

        Raises:
            Ddi2SdmxError: If an artefact would be overwritten.

        ---

        Refuse d'envoyer ``data`` s'il changerait une version publiée.
        """
        from ddi2sdmx.registry.diff import Snapshot, compare

        clashes = [
            str(art)
            for art, before in (self.held_copies(data) if pairs is None else pairs)
            if before is not None
            and compare(Snapshot({art.key: before}), Snapshot({art.key: art}))
        ]
        if clashes:
            raise Ddi2SdmxError(
                "The registry already has different content at these versions, "
                "and sending would overwrite it: "
                + ", ".join(clashes)
                + ". "
                + (f"{why} " if why else "")
                + "Remove or rename them in the registry, then run apply again."
            )

    def _get(self, url: str, params: dict[str, str]) -> bytes | None:
        import httpx

        try:
            with self._client() as client:
                response = client.get(
                    url,
                    params=params,
                    headers={"Accept": _ACCEPT_21},
                    auth=self._auth(),
                )
                if response.status_code == 406:
                    # Not expressible in SDMX-ML 2.1: ask for 3.0 instead.
                    response = client.get(
                        url,
                        params=params,
                        headers={"Accept": _ACCEPT_30},
                        auth=self._auth(),
                    )
        except httpx.HTTPError as exc:
            raise Ddi2SdmxError(
                f"Could not reach the registry at {url}: {exc}"
            ) from exc
        if response.status_code == 404:
            # A registry says "not found" in SDMX or plain text; a web page
            # means the address is not a registry's REST API at all.
            if "html" in response.headers.get("content-type", "").lower():
                raise Ddi2SdmxError(
                    f"{url} answered 404 with a web page, not an SDMX answer: "
                    "check --registry (for FMR it ends in /sdmxapi/rest)."
                )
            return None
        if response.status_code >= 400:
            raise Ddi2SdmxError(
                f"The registry refused {url}: HTTP {response.status_code} "
                f"{_first_line(response.text)}"
            )
        return response.content

    def submit(self, data: bytes) -> SubmitResult:
        """Send a structure message to the registry.

        Raises:
            Ddi2SdmxError: If there are no credentials or the registry
                cannot be reached.

        ---

        Envoie un message de structure au registre.
        """
        response = self._post(
            self.submit_url, content=data, headers=self._submit_headers()
        )
        return self._result(response)

    def _post(self, url: str, **kwargs: Any) -> httpx.Response:  # noqa: ANN401
        """POST to ``url`` with the credentials; ``kwargs`` go to httpx."""
        import httpx

        self.check_credentials()
        try:
            with self._client() as client:
                return client.post(url, auth=self._auth(), **kwargs)
        except httpx.HTTPError as exc:
            raise Ddi2SdmxError(
                f"Could not reach the registry at {url}: {exc}"
            ) from exc

    def _submit_headers(self) -> dict[str, str]:
        return {"Content-Type": "application/xml"}

    def _result(self, response: httpx.Response) -> SubmitResult:
        messages = _answer_lines(response.content)
        failed = any(line.startswith(("Failure", "Error")) for line in messages)
        ok = response.status_code in (200, 201) and not failed
        if not messages and not ok:
            messages = [f"HTTP {response.status_code} {_first_line(response.text)}"]
        return SubmitResult(ok, response.status_code, messages)


class FmrRegistry(RegistryClient):
    """Fusion Metadata Registry.

    Args:
        action: FMR import action. ``"auto"`` (default) uses ``Append``
            for a structure the registry does not have yet, and
            ``Replace`` for a new version of one it has: FMR refuses
            ``Append`` for any new version of an existing artefact, and
            ``Replace`` keeps the earlier versions. Different content at
            the same version is never overwritten (see
            :meth:`RegistryClient.before_submit`). ``"Append"``,
            ``"Merge"`` or ``"Replace"`` force that action.
        metadata_url: Where to POST metadata reports (SDMX-JSON). Defaults
            to ``https://host/ws/secure/sdmx/v2/metadata`` when
            ``base_url`` has ``/ws/`` in it.
    """

    kind = "fmr"
    submit_format = "sdmx-ml-3.0"

    def __init__(
        self,
        base_url: str,
        submit_url: str | None = None,
        token: str | None = None,
        user: str | None = None,
        password: str | None = None,
        transport: httpx.BaseTransport | None = None,
        timeout: float = 60.0,
        action: str = "auto",
        metadata_url: str | None = None,
    ) -> None:
        """Talk to the FMR whose SDMX REST base URL is ``base_url``."""
        if action not in ("auto", "Append", "Merge", "Replace"):
            raise Ddi2SdmxError(
                f"Unknown FMR action {action!r}: use auto, Append, Merge or Replace."
            )
        self.action = action
        self._effective_action = "Append" if action == "auto" else action
        super().__init__(
            base_url, submit_url, token, user, password, transport, timeout
        )
        host, ws, _ = self.base_url.partition("/ws/")
        default = f"{host}/ws/secure/sdmx/v2/metadata" if ws else None
        self._metadata_url = metadata_url or default

    @property
    def metadata_url(self) -> str:
        """Where metadata reports are sent.

        Raises:
            Ddi2SdmxError: If it was not given and cannot be told from
                the base URL.
        """
        if self._metadata_url is None:
            raise Ddi2SdmxError(
                "Cannot tell where this FMR takes metadata reports: pass "
                "--metadata-url (usually https://host/ws/secure/sdmx/v2/metadata)."
            )
        return self._metadata_url

    def submit_metadata(self, data: bytes) -> SubmitResult:
        """Send an SDMX-JSON metadata message to :attr:`metadata_url`.

        Raises:
            Ddi2SdmxError: If there are no credentials or FMR cannot be
                reached.

        ---

        Envoie un message de métadonnées SDMX-JSON à FMR.
        """
        response = self._post(
            self.metadata_url,
            content=data,
            headers={"Content-Type": "application/json"},
        )
        errors = _json_errors(response)
        if errors is None:
            return self._result(response)
        ok = response.status_code in (200, 201, 202, 204) and not errors
        if not errors and not ok:
            errors = [f"HTTP {response.status_code} {_first_line(response.text)}"]
        return SubmitResult(ok, response.status_code, errors)

    def _default_submit_url(self) -> str:
        if "/ws/public/" in self.base_url:
            return self.base_url.replace("/ws/public/", "/ws/secure/")
        return self.base_url

    def _submit_headers(self) -> dict[str, str]:
        return {"Content-Type": "application/xml", "Action": self._effective_action}

    def before_submit(
        self, data: bytes, new_dsd: bool, create_agency: bool, send: bool = True
    ) -> list[str]:
        """Pick the action, make sure the agency exists, and never overwrite.

        Returns:
            The agencies added to the registry's agency scheme, or that
            would be added when ``send`` is ``False``.

        Raises:
            Ddi2SdmxError: If the agency is not in the registry and
                ``create_agency`` is false, or an artefact would be
                overwritten.

        ---

        Choisit l'action, vérifie que l'organisme existe et n'écrase rien.
        """
        if self.action == "auto":
            self._effective_action = "Append" if new_dsd else "Replace"
        root = parse_message(data)
        agencies = sorted(
            {e.get("agencyID") or "" for e in root.iter() if e.get("agencyID")}
        )
        missing = [a for a in agencies if a != "SDMX" and not self._has_agency(a)]
        if missing and not create_agency:
            raise Ddi2SdmxError(
                f"The registry has no agency {', '.join(missing)}. Ask its "
                "administrator to add it, or pass --create-agency to add it "
                "to the registry's agency scheme (SDMX:AGENCIES)."
            )
        for agency in missing if send else []:
            answer = self.submit_with_action(agency_message(agency), "Merge")
            if not answer.ok:
                raise Ddi2SdmxError(
                    f"Could not add agency {agency}: " + "; ".join(answer.messages)
                )
        super().before_submit(data, new_dsd, create_agency, send)
        return missing

    def _has_agency(self, agency: str) -> bool:
        held = self._get(f"{self.base_url}/agencyscheme/SDMX/AGENCIES/latest", {})
        if held is None:
            return False
        root = parse_message(held)
        return any(
            e.get("id") == agency
            for e in root.iter()
            if isinstance(e.tag, str) and etree.QName(e).localname == "Agency"
        )

    def submit_with_action(self, data: bytes, action: str) -> SubmitResult:
        """Send ``data`` with this FMR import ``action``, just this once.

        Args:
            data: An SDMX-ML structure message.
            action: ``"Append"``, ``"Merge"`` or ``"Replace"``.

        Returns:
            The registry's answer.

        ---

        Envoie ``data`` avec cette action d'import FMR, une seule fois.
        """
        saved, self._effective_action = self._effective_action, action
        try:
            return self.submit(data)
        finally:
            self._effective_action = saved


class DotStatRegistry(RegistryClient):
    """.Stat Suite, through its NSI web service and Transfer service.

    Args:
        transfer_url: Base URL of the .Stat Transfer service, without its
            API version, e.g. ``https://transfer.example.org``. Needed
            only for reference metadata.
        dataspace: The Transfer service's name for the data space this
            NSI serves, e.g. ``design``.
    """

    kind = "dotstat"
    submit_format = "sdmx-ml-2.1"
    #: Seconds between two status requests to the Transfer service.
    poll_seconds = 2.0

    def __init__(
        self,
        base_url: str,
        submit_url: str | None = None,
        token: str | None = None,
        user: str | None = None,
        password: str | None = None,
        transport: httpx.BaseTransport | None = None,
        timeout: float = 60.0,
        transfer_url: str | None = None,
        dataspace: str | None = None,
    ) -> None:
        """Talk to the NSI whose SDMX REST base URL is ``base_url``."""
        super().__init__(
            base_url, submit_url, token, user, password, transport, timeout
        )
        self.transfer_url = transfer_url.rstrip("/") if transfer_url else None
        self.dataspace = dataspace

    def _default_submit_url(self) -> str:
        return f"{self.base_url}/structure"

    def check_transfer(self) -> None:
        """Make sure the Transfer service can be used.

        Raises:
            Ddi2SdmxError: If its URL, the dataspace or a token is missing.

        ---

        Vérifie que le service Transfer peut être utilisé.
        """
        if not self.transfer_url:
            raise Ddi2SdmxError(
                "The .Stat Suite takes reference metadata through its Transfer "
                "service: pass --transfer-url (e.g. https://transfer.example.org)."
            )
        if not self.dataspace:
            raise Ddi2SdmxError(
                "Pass --dataspace: the Transfer service's name for the data "
                "space this NSI serves (e.g. design)."
            )
        if not self._token:
            raise Ddi2SdmxError(
                "The .Stat Transfer service needs a Bearer token: set "
                "DDI2SDMX_REGISTRY_TOKEN."
            )

    def transfer_endpoint(self, path: str) -> str:
        """The Transfer service URL for ``path``, e.g. ``import/sdmxFile``."""
        self.check_transfer()
        return f"{self.transfer_url}/{_TRANSFER_API}/{path}"

    def init_dataflow(self, dataflow: str) -> SubmitResult:
        """Ask the Transfer service to set up ``dataflow`` after a change.

        The .Stat Suite does this once the DSD names its metadata
        structure, before it takes any reference metadata for it.

        Args:
            dataflow: ``AGENCY:ID(VERSION)``.

        Raises:
            Ddi2SdmxError: If another initialisation is running (HTTP 409).

        ---

        Demande au service Transfer d'initialiser le Dataflow.
        """
        response = self._post(
            self.transfer_endpoint("init/dataflow"),
            data={"dataspace": self.dataspace or "", "dataflow": dataflow},
        )
        if response.status_code == 409:
            raise Ddi2SdmxError(
                f"Another initialisation of {dataflow} is running in "
                f"{self.dataspace}: run apply again in a minute."
            )
        return _transfer_result(response)

    def import_metadata(self, csv_text: str, dataflow: str, lang: str) -> SubmitResult:
        """Send a reference metadata report as SDMX-CSV.

        Args:
            csv_text: The report, e.g. from
                :func:`ddi2sdmx.metadata_formats.report_dotstat_csv`.
            dataflow: ``AGENCY:ID(VERSION)``.
            lang: The language of the service's messages.

        Returns:
            The answer, with the request ID to follow with
            :meth:`wait_for` when the service gave one.

        ---

        Envoie un rapport de métadonnées de référence en SDMX-CSV.
        """
        flow_id = dataflow.split(":", 1)[-1].split("(", 1)[0]
        response = self._post(
            self.transfer_endpoint("import/sdmxFile"),
            data={
                "dataspace": self.dataspace or "",
                "dataflow": dataflow,
                "lang": lang,
            },
            files={
                "file": (
                    f"{flow_id}_metadata.csv",
                    csv_text.encode("utf-8"),
                    "text/csv",
                )
            },
        )
        return _transfer_result(response)

    def wait_for(self, request_id: str, seconds: float) -> SubmitResult:
        """Follow a Transfer request until it ends, for ``seconds`` at most.

        Asks ``POST {transfer}/3/status/request`` every
        :attr:`poll_seconds`.

        Returns:
            The outcome; still ``ok`` when the request had not ended in
            time, with a line saying so.

        ---

        Suit une requête du service Transfer jusqu'à sa fin, pendant
        ``seconds`` au plus.
        """
        import time

        polls = max(1, math.ceil(seconds / self.poll_seconds))
        for n in range(polls):
            if n:
                time.sleep(self.poll_seconds)
            response = self._post(
                self.transfer_endpoint("status/request"),
                data={"dataspace": self.dataspace or "", "id": request_id},
            )
            ended, answer = _status_result(response, request_id)
            if ended:
                return answer
        answer.messages.append(
            f"Still running after {seconds:g} s: follow request {request_id} "
            "in the .Stat Data Lifecycle Manager."
        )
        return answer


#: Registry types by command-line name.
REGISTRY_TYPES: dict[str, type[RegistryClient]] = {
    "fmr": FmrRegistry,
    "dotstat": DotStatRegistry,
}


def make_registry(kind: str, base_url: str, **kwargs: Any) -> RegistryClient:  # noqa: ANN401
    """Return a client for registry type ``kind`` (``fmr`` or ``dotstat``).

    Raises:
        Ddi2SdmxError: If the type is unknown.

    ---

    Retourne un client pour le type de registre ``kind``.
    """
    try:
        cls = REGISTRY_TYPES[kind]
    except KeyError:
        raise Ddi2SdmxError(
            f"Unknown registry type {kind!r}: use {' or '.join(REGISTRY_TYPES)}."
        ) from None
    return cls(base_url, **kwargs)


def _bearer(token: str) -> Any:  # noqa: ANN401 - an httpx.Auth
    """Httpx auth that sends ``Authorization: Bearer <token>``."""
    import httpx

    class Bearer(httpx.Auth):
        def auth_flow(self, request: httpx.Request) -> Any:  # noqa: ANN401
            request.headers["Authorization"] = f"Bearer {token}"
            yield request

    return Bearer()


#: REST resource for each kind of artefact ddi2sdmx publishes.
_KIND_PATHS = {
    "Codelist": "codelist",
    "ConceptScheme": "conceptscheme",
    "DataStructure": "datastructure",
    "Dataflow": "dataflow",
    "MetadataStructure": "metadatastructure",
    "Metadataflow": "metadataflow",
}


def agency_message(agency: str) -> bytes:
    """An SDMX-ML 3.0 message adding ``agency`` to SDMX:AGENCIES(1.0)."""
    from ddi2sdmx.reproducible import content_id, prepared_time

    s30 = "http://www.sdmx.org/resources/sdmxml/schemas/v3_0"
    when = prepared_time().isoformat(timespec="seconds").replace("+00:00", "Z")
    body = (
        f'<str:AgencySchemes><str:AgencyScheme id="AGENCIES" agencyID="SDMX" '
        f'version="1.0"><com:Name xml:lang="en">SDMX Agency Scheme</com:Name>'
        f'<str:Agency id="{agency}"><com:Name xml:lang="en">{agency}</com:Name>'
        f"</str:Agency></str:AgencyScheme></str:AgencySchemes>"
    )
    return (
        f'<?xml version="1.0" encoding="UTF-8"?><mes:Structure '
        f'xmlns:mes="{s30}/message" xmlns:str="{s30}/structure" '
        f'xmlns:com="{s30}/common"><mes:Header><mes:ID>'
        f"{content_id(body.encode())}</mes:ID><mes:Test>false</mes:Test>"
        f'<mes:Prepared>{when}</mes:Prepared><mes:Sender id="{agency}"/>'
        f"</mes:Header><mes:Structures>{body}</mes:Structures></mes:Structure>"
    ).encode()


def _first_line(text: str) -> str:
    return text.strip().splitlines()[0][:200] if text.strip() else ""


def _answer_lines(content: bytes) -> list[str]:
    """Status and error lines from an SDMX registry answer.

    Reads ``StatusMessage`` (FMR's SubmitStructureResponse: ``status``,
    the artefact URN and any texts) and ``ErrorMessage`` (``code`` and
    texts, as the NSI web service returns them).
    """
    if not content.strip():
        return []
    try:
        root = parse_message(content)
    except (etree.XMLSyntaxError, Ddi2SdmxError):
        return []
    lines: list[str] = []
    for elem in root.iter():
        if not isinstance(elem.tag, str):
            continue
        local = etree.QName(elem).localname
        if local == "SubmissionResult":
            urn = next((u.text for u in elem.iter("{*}URN") if u.text), "") or next(
                (u.get("urn", "") for u in elem.iter("{*}MaintainableObject")), ""
            )
            for status in elem.iter("{*}StatusMessage"):
                texts = [t.text or "" for t in status.iter("{*}Text") if t.text]
                lines.append(" ".join([status.get("status", "?"), urn, *texts]).strip())
        elif local == "ErrorMessage":
            texts = [t.text or "" for t in elem.iter("{*}Text") if t.text]
            lines.append(" ".join(["Error", elem.get("code", ""), *texts]).strip())
    return lines


def _json_body(response: httpx.Response) -> dict[str, Any] | None:
    """The answer as a JSON object, or ``None`` if it is not one."""
    try:
        body = response.json()
    except ValueError:
        return None
    return body if isinstance(body, dict) else None


def _json_errors(response: httpx.Response) -> list[str] | None:
    """The lines of an SDMX-JSON answer's ``errors``; ``None`` if not JSON."""
    body = _json_body(response)
    if body is None:
        return None
    lines = []
    for error in body.get("errors") or []:
        if isinstance(error, dict):
            parts = [str(error.get(k) or "") for k in ("code", "title", "detail")]
            lines.append(" ".join(["Error", *filter(None, parts)]))
        else:
            lines.append(f"Error {error}")
    return lines


def _transfer_result(response: httpx.Response) -> SubmitResult:
    """Read a Transfer answer: ``{"success": ..., "message": ..., "detail": ...}``."""
    body = _json_body(response) or {}
    lines = [str(body[k]) for k in ("message", "detail") if body.get(k)]
    ok = response.status_code in (200, 201) and body.get("success") is not False
    if not lines and not ok:
        lines = [f"HTTP {response.status_code} {_first_line(response.text)}"]
    found = _REQUEST_ID.search(" ".join(lines))
    return SubmitResult(
        ok, response.status_code, lines, found.group(1) if found else ""
    )


def _status_result(
    response: httpx.Response, request_id: str
) -> tuple[bool, SubmitResult]:
    """Read a Transfer request status: whether it ended, and how."""
    body = _json_body(response)
    if response.status_code >= 400 or body is None:
        line = f"HTTP {response.status_code} {_first_line(response.text)}"
        return True, SubmitResult(False, response.status_code, [line], request_id)
    status = str(body.get("executionStatus") or "")
    outcome = str(body.get("outcome") or "")
    lines = [" ".join(filter(None, [f"Request {request_id}:", status, outcome]))]
    lines += [
        str(log.get("message"))
        for log in body.get("logs") or []
        if isinstance(log, dict) and log.get("message")
    ]
    ended = status.lower() in ("completed", "timedout", "canceled")
    ok = outcome.lower() in ("success", "warning") if ended else True
    return ended, SubmitResult(ok, response.status_code, lines, request_id)
