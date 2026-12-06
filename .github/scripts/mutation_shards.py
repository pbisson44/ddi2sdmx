"""Print the mutant-name patterns of one mutation-testing shard, one per line.

Usage: python mutation_shards.py SHARD      (from the project root)
       python mutation_shards.py --list     (the shard names)

A whole-package ``mutmut run`` takes longer than one CI job may run, so the
weekly workflow splits it into shards that run side by side. Each shard is a
list of ``mutmut run`` patterns (``fnmatch``, on names such as
``ddi2sdmx.passes.x_select_wave__mutmut_3``). The slow modules, whose
functions nearly every test calls, get a shard each; ``rest`` takes every
module the others do not, so a new module is always mutated somewhere.

The split follows measured times: on 2026-11-22 the provenance, convert and
backends shards each took about 100 minutes of test time, ``rest`` about 60.
"""

import fnmatch
import sys
from pathlib import Path

SRC = Path("src")
PACKAGE = SRC / "ddi2sdmx"
SKIP = ("examples", "schemas")

SHARDS: dict[str, list[str]] = {
    "provenance": ["ddi2sdmx.provenance.*", "ddi2sdmx.lineage.*"],
    "convert": [
        "ddi2sdmx.x_*",
        "ddi2sdmx.xǁ*",
        "ddi2sdmx.passes.*",
        "ddi2sdmx.limits.*",
        "ddi2sdmx.parser.*",
    ],
    "backends": ["ddi2sdmx.backends.*"],
}


def _modules() -> list[str]:
    names = []
    for path in sorted(PACKAGE.rglob("*.py")):
        parts = path.relative_to(SRC).with_suffix("").parts
        if parts[1:2] and parts[1] in SKIP:
            continue
        if parts[-1] == "__init__":
            parts = parts[:-1]
        names.append(".".join(parts))
    return names


def rest() -> list[str]:
    """Patterns for every module that no named shard covers."""
    taken = [p for patterns in SHARDS.values() for p in patterns]
    patterns = []
    for module in _modules():
        probes = (f"{module}.x_probe", f"{module}.xǁProbeǁprobe")
        if not any(fnmatch.fnmatch(n, p) for n in probes for p in taken):
            patterns += [f"{module}.x_*", f"{module}.xǁ*"]
    return patterns


def main() -> int:
    """Print the patterns of the shard named on the command line."""
    shards = {**SHARDS, "rest": rest()}
    if sys.argv[1:] == ["--list"]:
        print("\n".join(shards))
        return 0
    if len(sys.argv) != 2 or sys.argv[1] not in shards:
        print(f"usage: mutation_shards.py {{{'|'.join(shards)}|--list}}")
        return 2
    print("\n".join(shards[sys.argv[1]]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
