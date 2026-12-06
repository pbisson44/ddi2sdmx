"""Read ddi2sdmx output with sdmxlib, an independent SDMX library.

Usage: python sdmxlib_crosscheck.py FILE...

Each file must parse strictly (sdmxlib refuses artefacts that break SDMX
rules) and pass sdmxlib's whole-message reference check. This runs in CI
only; ddi2sdmx itself never imports sdmxlib.
"""

import sys

import sdmxlib as sl

failed = False
for path in sys.argv[1:]:
    try:
        msg = sl.read(path)
        sl.validate(msg)
    except Exception as exc:  # report every file, then fail
        failed = True
        print(f"FAIL {path}: {type(exc).__name__}: {exc}")
    else:
        print(f"ok   {path}: {msg.data_structures.ids()}")
sys.exit(1 if failed else 0)
