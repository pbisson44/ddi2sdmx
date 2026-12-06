"""Coverage-guided fuzzing of the DDI readers with atheris.

Run from the project root (Linux, Python 3.12+):

    uv run python fuzz/fuzz_ddi.py -max_total_time=600 fuzz/corpus

The corpus folder starts from the test fixtures (copied on first run) and
grows with every input that reaches new code. Each input is checked by
``tests.fuzz_oracles.check``: no crash, the same result with either
reader, the same byte ranges, a stable canonical form. A failing input is
written to ``crash-*`` by libFuzzer; add it to ``tests/data/fuzz/`` so the
test suite replays it from then on.
"""

from __future__ import annotations

import shutil
import sys
from pathlib import Path

import atheris

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

with atheris.instrument_imports():
    from tests.fuzz_oracles import check


def one_input(data: bytes) -> None:
    check(data)


def main() -> None:
    corpus = next((Path(a) for a in sys.argv[1:] if not a.startswith("-")), None)
    if corpus is not None and not corpus.exists():
        corpus.mkdir(parents=True)
        for fixture in sorted((ROOT / "tests" / "data").glob("*.xml")):
            shutil.copy(fixture, corpus / fixture.name)
    atheris.Setup(sys.argv, one_input)
    atheris.Fuzz()


if __name__ == "__main__":
    main()
