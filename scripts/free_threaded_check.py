"""Run many conversions side by side on a free-threaded Python.

    python3.14t scripts/free_threaded_check.py tests/data             # as installed
    python3.14t -X gil=0 scripts/free_threaded_check.py tests/data    # GIL forced off

Every conversion must succeed. The report says whether the GIL was off,
and so whether ``convert_many`` used threads or processes. lxml has not
yet declared that it runs safely without the GIL, so importing it turns
the GIL back on unless ``-X gil=0`` forces it off (at your own risk).
With ``--require-threads`` the check also fails unless the GIL stayed off.
"""

from __future__ import annotations

import argparse
import sys
import time
import warnings
from pathlib import Path


def main() -> int:
    """Run the batch on the fixtures; exit 1 on a failure or a GIL surprise."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("data", type=Path, help="Folder of DDI files.")
    parser.add_argument("--rounds", type=int, default=6)
    parser.add_argument("--require-threads", action="store_true")
    args = parser.parse_args()

    warnings.simplefilter("ignore")  # wave notices; the GIL notice is reported below
    from ddi2sdmx import _json
    from ddi2sdmx.batch import convert_many, free_threaded

    if not hasattr(sys, "_is_gil_enabled"):
        print("Not a free-threaded Python build.")
        return 1
    threads = free_threaded()
    jobs = [
        (
            f"{path.name}#{n}",
            {"physical_path": path, "lang": ["en", "fr"], "dataflow": True},
        )
        for n in range(args.rounds)
        for path in sorted(args.data.glob("*.xml"))
    ]
    start = time.perf_counter()
    results = convert_many(jobs, workers=8)
    took = time.perf_counter() - start
    failed = [r.name for r in results if not r.ok]
    # CPython's documented way to ask; the underscore is its own naming.
    gil_on = sys._is_gil_enabled()  # noqa: SLF001
    print(
        f"{len(results)} conversions in {took:.2f} s on "
        f"{'threads' if threads else 'processes'}; failed: {failed or 'none'}; "
        f"GIL {'on' if gil_on else 'off'} at the end; orjson: {_json.using_orjson()}"
    )
    if failed:
        return 1
    if args.require_threads and (gil_on or not threads):
        print("The GIL did not stay off.")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
