"""Several people editing one conversion's settings at once.

A :class:`SharedSettings` holds the keys of a config file (``dimensions``,
``reuse_codelists``, ``lang``...) in a CRDT document (Yjs, through
``pycrdt``). Each person edits their own copy, offline if need be, and
exchanges updates in any order; every copy that has seen the same updates
holds the same settings. Concurrent changes to different keys both stay;
for the same key, one value wins, the same one everywhere.

Updates are plain bytes, so they can travel by any channel and be kept:
:meth:`SharedSettings.save` stores the current state in a
:class:`~ddi2sdmx.store.Store` under its content hash.

Values are kept as JSON text, so types come back exactly (TOML integers
stay integers). Install with ``pip install 'ddi2sdmx[coedit]'``.

---

Plusieurs personnes modifient en même temps les paramètres d'une
conversion ; toutes les copies convergent vers les mêmes valeurs.
"""

from __future__ import annotations

import json
from typing import TYPE_CHECKING, Any

from ddi2sdmx.config import CONFIG_KEYS
from ddi2sdmx.exceptions import Ddi2SdmxError

if TYPE_CHECKING:
    from ddi2sdmx.store import Store

__all__ = ["SharedSettings"]


def _pycrdt() -> Any:  # noqa: ANN401 - pycrdt has no type stubs
    try:
        import pycrdt
    except ImportError:
        raise Ddi2SdmxError(
            "Co-editing needs pycrdt: pip install 'ddi2sdmx[coedit]'."
        ) from None
    return pycrdt


class SharedSettings:
    """One person's copy of shared conversion settings.

    Examples:
        >>> alice, bob = SharedSettings(), SharedSettings()
        >>> alice["dimensions"] = ["SEX"]
        >>> bob["lang"] = ["en", "fr"]
        >>> bob.apply(alice.update()); alice.apply(bob.update())
        >>> alice.to_config() == bob.to_config()
        True

    ---

    La copie d'une personne des paramètres partagés.
    """

    def __init__(self, state: bytes | None = None) -> None:
        """Start empty, or from a ``state`` saved by :meth:`save` or :meth:`update`."""
        pycrdt = _pycrdt()
        self._doc = pycrdt.Doc()
        self._map = self._doc.get("settings", type=pycrdt.Map)
        if state:
            self.apply(state)

    def __setitem__(self, key: str, value: Any) -> None:  # noqa: ANN401
        """Set ``key`` to ``value``, a TOML-ready value."""
        if key not in CONFIG_KEYS:
            raise Ddi2SdmxError(
                f"Unknown setting {key!r}. Allowed: {', '.join(CONFIG_KEYS)}."
            )
        self._map[key] = json.dumps(value, sort_keys=True, default=str)

    def __getitem__(self, key: str) -> Any:  # noqa: ANN401
        """The value of ``key``."""
        return json.loads(str(self._map[key]))

    def __delitem__(self, key: str) -> None:
        """Remove ``key``."""
        del self._map[key]

    def __contains__(self, key: object) -> bool:
        """Whether ``key`` is set."""
        return key in self._map

    def to_config(self) -> dict[str, Any]:
        """The settings, as a config file would hold them."""
        return {
            key: json.loads(str(self._map[key])) for key in sorted(self._map.keys())
        }

    def update(self, since: bytes | None = None) -> bytes:
        """Changes to send to others.

        All of them, or those another copy lacks given its
        :meth:`state_vector`.
        """
        return bytes(self._doc.get_update(since) if since else self._doc.get_update())

    def state_vector(self) -> bytes:
        """What this copy has seen, for :meth:`update` on another copy."""
        return bytes(self._doc.get_state())

    def apply(self, update: bytes) -> None:
        """Merge changes from another copy (in any order, any number of times)."""
        self._doc.apply_update(update)

    def save(self, store: Store) -> str:
        """Keep the full state in ``store``; return its content hash."""
        return store.put("bytes", self.update())

    @classmethod
    def load(cls, store: Store, digest: str) -> SharedSettings:
        """A copy from a state saved with :meth:`save`."""
        data = store.get(digest)
        if not isinstance(data, bytes):
            raise Ddi2SdmxError(f"{digest} is not saved settings.")
        return cls(data)

    def to_toml(self) -> str:
        """The settings as TOML lines, for a config file."""
        lines = []
        for key, value in self.to_config().items():
            if isinstance(value, dict):
                inner = ", ".join(f"{k} = {json.dumps(v)}" for k, v in value.items())
                lines.append(f"{key} = {{ {inner} }}")
            else:
                lines.append(f"{key} = {json.dumps(value)}")
        return "\n".join(lines) + "\n"
