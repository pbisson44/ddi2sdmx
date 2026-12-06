"""Small helpers that let tests say "this is there" and stay typed."""

from __future__ import annotations

import json
from pathlib import Path
from typing import TYPE_CHECKING, Any, TypeVar

import httpx
from lxml import etree

if TYPE_CHECKING:
    from ddi2sdmx import ConversionResult
    from ddi2sdmx.backends.structure import StructureMessage

__all__ = [
    "FMR_OK",
    "TRANSFER_ANSWERS",
    "V21",
    "FakeRegistry",
    "agency_scheme",
    "ddi33_file",
    "found",
    "structure_of",
    "xml_syntax_error",
]

T = TypeVar("T")


def found(value: T | None) -> T:
    """``value``, which the test expects to exist (an element, a text...)."""
    assert value is not None
    return value


def structure_of(result: ConversionResult) -> StructureMessage:
    """The message of a :func:`ddi2sdmx.convert` result (always set)."""
    return found(result.structure)


_DDI_33_OPEN = (
    '<?xml version="1.0" encoding="UTF-8"?>'
    '<FragmentInstance xmlns="ddi:instance:3_3"'
    ' xmlns:r="ddi:reusable:3_3"'
    ' xmlns:lp="ddi:logicalproduct:3_3"'
    ' xmlns:pi="ddi:physicalinstance:3_3"'
    ' xmlns:dc="ddi:datacollection:3_3">'
)
_DDI_33_CLOSE = "</FragmentInstance>"


def ddi33_file(tmp_path: Path, fragments: str, name: str = "test.xml") -> Path:
    """A DDI-L 3.3 FragmentInstance file holding ``fragments``."""
    path = tmp_path / name
    path.write_text(_DDI_33_OPEN + fragments + _DDI_33_CLOSE, encoding="utf-8")
    return path


def xml_syntax_error() -> etree.XMLSyntaxError:
    """A real ``XMLSyntaxError`` from lxml, not a hand-made one."""
    try:
        etree.fromstring(b"<bad")
    except etree.XMLSyntaxError as exc:
        return exc
    raise AssertionError("unreachable")  # pragma: no cover


# --- A registry served from memory -------------------------------------------

FMR_OK = b"""<?xml version="1.0" encoding="UTF-8"?>
<mes:RegistryInterface
    xmlns:mes="http://www.sdmx.org/resources/sdmxml/schemas/v2_1/message"
    xmlns:reg="http://www.sdmx.org/resources/sdmxml/schemas/v2_1/registry">
  <mes:SubmitStructureResponse>
    <reg:SubmissionResult>
      <reg:SubmittedStructure action="Append"><reg:MaintainableObject>
        <URN>urn:sdmx:org.sdmx.infomodel.datastructure.DataStructure=ca.example:S(2.0.0)</URN>
      </reg:MaintainableObject></reg:SubmittedStructure>
      <reg:StatusMessage status="Success"/>
    </reg:SubmissionResult>
  </mes:SubmitStructureResponse>
</mes:RegistryInterface>"""


def agency_scheme(*agencies: str) -> bytes:
    """FMR's SDMX:AGENCIES scheme holding ``agencies``."""
    items = "".join(
        f'<str:Agency id="{a}"><com:Name xml:lang="en">{a}</com:Name></str:Agency>'
        for a in agencies
    )
    return (
        f'<mes:Structure xmlns:mes="{V21}/message" xmlns:str="{V21}/structure" '
        f'xmlns:com="{V21}/common"><mes:Structures><str:OrganisationSchemes>'
        f'<str:AgencyScheme id="AGENCIES" agencyID="SDMX" version="1.0">'
        f"{items}</str:AgencyScheme></str:OrganisationSchemes></mes:Structures>"
        "</mes:Structure>"
    ).encode()


V21 = "http://www.sdmx.org/resources/sdmxml/schemas/v2_1"


#: What the .Stat Transfer service answers by default, by endpoint.
TRANSFER_ANSWERS: dict[str, tuple[int, Any]] = {
    "init/dataflow": (200, {"success": True, "message": "Dataflow initialised."}),
    "import/sdmxFile": (
        200,
        {
            "success": True,
            "message": "The request with index 42 was successfully registered.",
        },
    ),
    "status/request": (
        200,
        {
            "requestId": 42,
            "executionStatus": "Completed",
            "outcome": "Success",
            "logs": [{"message": "1 metadata row imported.", "level": "INFO"}],
        },
    ),
}


class FakeRegistry:
    """Serves one DSD over SDMX REST and records submissions.

    ``versions`` maps ``"{kind}/{agency}/{version}"`` (e.g.
    ``"codelist/ca.example/2.0.0"``) to what the registry holds there;
    ``agencies`` is FMR's agency scheme (``None``: no scheme at all).
    ``metadata_answer`` is FMR's answer to a metadata report, and
    ``transfer`` the .Stat Transfer service's answers by endpoint (e.g.
    ``"status/request"``), given in turn, the last one repeated.
    """

    def __init__(
        self,
        held: bytes | None,
        submit_status: int = 200,
        submit_body: bytes = FMR_OK,
        fetch_status: int | None = None,
        versions: dict[str, bytes] | None = None,
        agencies: list[str] | None = None,
        metadata_answer: tuple[int, Any] = (201, {"meta": {}}),
        transfer: dict[str, list[tuple[int, Any]]] | None = None,
    ) -> None:
        self.held = held
        self.submit_status = submit_status
        self.submit_body = submit_body
        self.fetch_status = fetch_status
        self.versions = versions or {}
        self.agencies = ["ca.example"] if agencies is None else agencies
        self.metadata_answer = metadata_answer
        self.transfer = transfer or {}
        self.requests: list[httpx.Request] = []

    def __call__(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        path = request.url.path
        if request.method == "GET":
            return self._read(path)
        if path.endswith("/sdmx/v2/metadata"):
            return _json_response(*self.metadata_answer)
        if "/3/" in path:
            endpoint = path.rsplit("/3/", 1)[1]
            answers = self.transfer.get(endpoint) or [TRANSFER_ANSWERS[endpoint]]
            return _json_response(*(answers.pop(0) if len(answers) > 1 else answers[0]))
        if b"AgencyScheme" in request.content:
            self.agencies.append("added")
            return httpx.Response(200, content=FMR_OK)
        return httpx.Response(self.submit_status, content=self.submit_body)

    def _read(self, path: str) -> httpx.Response:
        if self.fetch_status:
            return httpx.Response(self.fetch_status, text="boom")
        if "/agencyscheme/" in path:
            if not self.agencies:
                return httpx.Response(404, text="not found")
            return httpx.Response(200, content=agency_scheme(*self.agencies))
        if "/all/" in path:
            kind, agency, _all, version = path.split("/")[-4:]
            there = self.versions.get(f"{kind}/{agency}/{version}")
            if there is None:
                return httpx.Response(404, text="not found")
            return httpx.Response(200, content=there)
        if self.held is None:
            return httpx.Response(404, text="not found")
        return httpx.Response(200, content=self.held)

    @property
    def posts(self) -> list[httpx.Request]:
        """The POST requests, in order."""
        return [r for r in self.requests if r.method == "POST"]


def _json_response(status: int, body: Any) -> httpx.Response:  # noqa: ANN401
    """A response with ``body``: bytes as they are, anything else as JSON."""
    if isinstance(body, bytes):
        return httpx.Response(status, content=body)
    return httpx.Response(
        status,
        content=json.dumps(body).encode(),
        headers={"Content-Type": "application/json"},
    )
