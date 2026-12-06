"""Sign outputs with Sigstore, and check those signatures.

:func:`sign_file` signs a file with a short-lived certificate tied to an
OpenID Connect identity (a GitHub Actions workflow, say) and writes a
Sigstore bundle next to it (``FILE.sigstore.json``); the signature is
logged in Sigstore's public transparency log. :func:`verify_file` checks
a file against its bundle and the identity expected to have signed it.

No key to keep: the identity is the key. The token comes from
``DDI2SDMX_SIGSTORE_TOKEN``, or from the environment it runs in (GitHub
Actions with ``id-token: write``, GitLab, Buildkite, Google Cloud); an
interactive browser sign-in is not offered. Sign the canonical form
(``--canonical``) so that the signature covers content, not layout.

Install with ``pip install 'ddi2sdmx[sign]'``.

---

Signer les sorties avec Sigstore et vérifier ces signatures.
"""

from __future__ import annotations

import os
from pathlib import Path

from ddi2sdmx.exceptions import Ddi2SdmxError

__all__ = ["bundle_path", "sign_file", "verify_file"]

_TOKEN_VARIABLE = "DDI2SDMX_SIGSTORE_TOKEN"  # noqa: S105 - a variable's name


def _require() -> None:
    try:
        import sigstore  # noqa: F401
    except ImportError:
        raise Ddi2SdmxError(
            "Signing needs sigstore: pip install 'ddi2sdmx[sign]'."
        ) from None


def bundle_path(path: Path) -> Path:
    """Where the bundle of ``path`` is kept: ``path`` + ``.sigstore.json``."""
    return path.with_name(path.name + ".sigstore.json")


def sign_file(path: Path | str, staging: bool = False) -> Path:
    """Sign ``path``; write and return its Sigstore bundle.

    Args:
        path: The file to sign.
        staging: Use Sigstore's staging services (for tests).

    Raises:
        Ddi2SdmxError: If there is no identity token, or signing fails.

    ---

    Signe ``path`` ; écrit et retourne son paquet Sigstore.
    """
    _require()
    from sigstore.errors import Error as SigstoreError
    from sigstore.models import ClientTrustConfig
    from sigstore.oidc import IdentityToken, detect_credential
    from sigstore.sign import SigningContext

    path = Path(path)
    if not path.is_file():
        raise Ddi2SdmxError(f"File not found: {path}")
    hint = (
        f"set {_TOKEN_VARIABLE}, or run where an OpenID Connect token is "
        "available (GitHub Actions with 'id-token: write')."
    )
    raw = os.environ.get(_TOKEN_VARIABLE)
    if not raw:
        try:
            raw = detect_credential()
        except SigstoreError as exc:
            # A CI job whose token cannot be fetched, e.g. without the
            # id-token permission.
            raise Ddi2SdmxError(f"No identity to sign with ({exc}): {hint}") from exc
    if not raw:
        raise Ddi2SdmxError(f"No identity to sign with: {hint}")
    try:
        trust = (
            ClientTrustConfig.staging() if staging else ClientTrustConfig.production()
        )
        context = SigningContext.from_trust_config(trust)
        with context.signer(IdentityToken(raw)) as signer:
            bundle = signer.sign_artifact(path.read_bytes())
    except Exception as exc:
        raise Ddi2SdmxError(f"Signing {path.name} failed: {exc}") from exc
    out = bundle_path(path)
    out.write_text(bundle.to_json(), encoding="utf-8")
    return out


def verify_file(
    path: Path | str,
    identity: str,
    issuer: str,
    bundle: Path | str | None = None,
    staging: bool = False,
) -> None:
    """Check that ``identity``, signing in at ``issuer``, signed ``path``.

    Args:
        path: The signed file.
        identity: Who must have signed: an e-mail, or a workflow URI such
            as ``https://github.com/ORG/REPO/.github/workflows/x.yml@refs/heads/main``.
        issuer: Their sign-in service, e.g.
            ``https://token.actions.githubusercontent.com``.
        bundle: The bundle; by default the one next to ``path``.
        staging: Use Sigstore's staging trust root.

    Raises:
        Ddi2SdmxError: If the signature does not hold, or cannot be
            checked: no bundle, a file that is not a bundle, or Sigstore's
            trust root out of reach (checking needs the network).

    ---

    Vérifie que ``identity`` a signé ``path``.
    """
    _require()
    from sigstore.errors import VerificationError
    from sigstore.models import Bundle
    from sigstore.verify import Verifier
    from sigstore.verify.policy import Identity

    path = Path(path)
    where = Path(bundle) if bundle is not None else bundle_path(path)
    for needed in (path, where):
        if not needed.is_file():
            raise Ddi2SdmxError(f"File not found: {needed}")
    try:
        verifier = Verifier.staging() if staging else Verifier.production()
    except Exception as exc:
        raise Ddi2SdmxError(
            f"Could not check {path.name}: Sigstore's trust root could not be "
            f"fetched, and checking needs the network ({exc})."
        ) from exc
    try:
        signed = Bundle.from_json(where.read_bytes())
    except Exception as exc:
        raise Ddi2SdmxError(f"{where.name} is not a Sigstore bundle: {exc}") from exc
    try:
        verifier.verify_artifact(
            path.read_bytes(), signed, Identity(identity=identity, issuer=issuer)
        )
    except VerificationError as exc:
        raise Ddi2SdmxError(
            f"The signature of {path.name} does not hold: {exc}"
        ) from exc
    except Exception as exc:
        raise Ddi2SdmxError(f"Could not check {path.name}: {exc}") from exc
