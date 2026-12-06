"""Make every output byte-for-byte reproducible.

The same input with the same settings gives the same bytes:

- the message ID is a fingerprint (BLAKE3) of the structures in the
  message, not a random number;
- the preparation time is the one you give, or ``SOURCE_DATE_EPOCH``
  (the reproducible-builds convention) when it is set, or the current
  time to the second.

---

Rendre chaque sortie reproductible octet pour octet : l'ID du message
est une empreinte (BLAKE3) de son contenu, et l'heure de préparation
vient de l'appelant, de ``SOURCE_DATE_EPOCH`` ou de l'horloge.
"""

from __future__ import annotations

import os
from datetime import UTC, datetime
from typing import Any

from blake3 import blake3

from ddi2sdmx import _json
from ddi2sdmx.exceptions import Ddi2SdmxError

__all__ = [
    "canonical_json",
    "content_id",
    "object_hash",
    "prepared_time",
]

#: Hex digits of the fingerprint kept in a message ID (64 bits).
_ID_DIGITS = 16


def prepared_time(prepared: datetime | None = None) -> datetime:
    """Return the preparation time to write in a message header.

    Args:
        prepared: A time chosen by the caller. A time without a time
            zone is taken as UTC.

    Returns:
        ``prepared``; else the time in ``SOURCE_DATE_EPOCH`` (seconds
        since 1970) when that environment variable is set; else now,
        to the second, in UTC.

    Raises:
        Ddi2SdmxError: If ``SOURCE_DATE_EPOCH`` is not a whole number.

    ---

    Retourne l'heure de préparation à écrire dans l'en-tête d'un
    message : celle de l'appelant, sinon ``SOURCE_DATE_EPOCH``, sinon
    maintenant (UTC, à la seconde).
    """
    if prepared is not None:
        return prepared if prepared.tzinfo else prepared.replace(tzinfo=UTC)
    epoch = os.environ.get("SOURCE_DATE_EPOCH", "").strip()
    if epoch:
        try:
            return datetime.fromtimestamp(int(epoch), UTC)
        except ValueError:
            raise Ddi2SdmxError(
                "SOURCE_DATE_EPOCH must be a whole number of seconds since "
                f"1970-01-01, not {epoch!r}."
            ) from None
    return datetime.now(UTC).replace(microsecond=0)


def content_id(data: bytes, prefix: str = "DDI2SDMX_") -> str:
    """Return a message ID that fingerprints ``data``.

    Identical content gives the identical ID; any change gives a new one.

    ---

    Retourne un ID de message qui est l'empreinte de ``data``.
    """
    return prefix + blake3(data).hexdigest()[:_ID_DIGITS].upper()


def canonical_json(value: Any) -> bytes:  # noqa: ANN401
    """``value`` as compact JSON with sorted keys: one text per value."""
    return _json.dumps(value, sort_keys=True)


def object_hash(kind: str, data: bytes) -> str:
    """The BLAKE3 hash naming ``data`` of ``kind`` (``"artefact"``, ``"tree"``...).

    The kind is hashed too, so equal bytes of different kinds get different
    names.
    """
    return blake3(kind.encode() + b"\0" + data).hexdigest()
