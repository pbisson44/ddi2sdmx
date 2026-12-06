"""Ireland Labour Force Survey — Per-quarter conversion demo.

This script converts each survey wave (physical instance) in the LFS
series file to its own SDMX 3.0 DSD. It shows:
- How to link physical instances to their specific variables.
- Variable counts that change between quarters.
- How to produce one DSD per wave and save it to disk.

Run from the repo root:

    python demo/demo_lfs_quarterly.py

By default it processes all 22 waves. To run a quick test with one wave:

    python demo/demo_lfs_quarterly.py --one

---

Démonstration de la conversion trimestrielle de l'EPA irlandaise.

Ce script convertit chaque vague d'enquête en sa propre DSD SDMX 3.0.
Il montre comment relier les instances physiques à leurs variables.

    python demo/demo_lfs_quarterly.py

Pour tester rapidement avec une seule vague :

    python demo/demo_lfs_quarterly.py --one
"""

from __future__ import annotations

import sys
import time
from pathlib import Path

# Allow running from the repo root without installing the package
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

import warnings

from ddi2sdmx.parser.detect import build_ns, detect_ddi_version
from ddi2sdmx.parser.document import parse_document
from ddi2sdmx.transform.id_utils import sdmx_id
from ddi2sdmx.transform.sdmx_builder import build_sdmx_xml
from ddi2sdmx.transform.validate import validate_sdmx_bytes

DEMO_DIR = Path(__file__).parent
SERIES_FILE = DEMO_DIR / "Ireland_LFS_Series.xml"
OUT_DIR = DEMO_DIR / "quarterly_dsds"
AGENCY = "IE_CSO"


def main() -> None:
    """Convert each LFS wave to its own SDMX DSD.

    The file is read once with ``parse_document``; each wave then uses
    ``DdiDocument.variables_of``, the same rule as
    ``convert(physical_instance=...)``. For a single wave, the command
    line is simpler::

        ddi2sdmx convert --physical Ireland_LFS_Series.xml \\
            --physical-instance "Q3 2022 LFS" --validate

    ---

    Convertir chaque vague LFS en sa propre DSD SDMX. Le fichier est lu
    une seule fois ; chaque vague utilise ``DdiDocument.variables_of``.
    """
    one_only = "--one" in sys.argv

    if not SERIES_FILE.exists():
        print(f"ERROR: {SERIES_FILE} not found.", file=sys.stderr)
        sys.exit(1)

    print("=" * 65)
    print("Ireland LFS — Per-quarter SDMX conversion")
    print("EPA irlandaise — Conversion SDMX par trimestre")
    print("=" * 65)
    print(f"\nSource : {SERIES_FILE.name} ({SERIES_FILE.stat().st_size / 1e6:.1f} MB)")

    print("\nStep 1/3 : Reading the series file once…")
    t0 = time.perf_counter()
    ns = build_ns(detect_ddi_version(SERIES_FILE))
    doc = parse_document(SERIES_FILE, ns, "en")
    print(
        f"  {len(doc.physical_instances)} waves, {len(doc.variables)} variables, "
        f"{len(doc.codelists)} codelists  ({time.perf_counter() - t0:.1f}s)"
    )

    waves = doc.physical_instances[:1] if one_only else doc.physical_instances

    print("\nStep 2/3 : Converting and validating each wave…")
    OUT_DIR.mkdir(exist_ok=True)
    print(f"\n  {'Wave':<40} {'Vars':>5} {'Dims':>5} {'DSD size':>9}")
    print(f"  {'-' * 40} {'-' * 5} {'-' * 5} {'-' * 9}")

    t1 = time.perf_counter()
    for pi in waves:
        wave_vars = doc.variables_of(pi)
        with warnings.catch_warnings():
            # Every coded variable is a dimension here; real use would
            # pick a few with dimensions=[...].
            warnings.simplefilter("ignore")
            sdmx_bytes = build_sdmx_xml(
                variables=wave_vars,
                codelists=doc.codelists,
                agency_id=AGENCY,
                dsd_id=sdmx_id(pi.label)[:64] or "LFS_DSD",
                dsd_name=pi.label,
                dsd_names=pi.labels,
                lang="en",
                dataflow=True,
            )
        validate_sdmx_bytes(sdmx_bytes)

        safe_label = pi.label.replace(" ", "_").replace("/", "-")[:60]
        (OUT_DIR / f"{safe_label}.xml").write_bytes(sdmx_bytes)
        n_dims = sdmx_bytes.count(b"<str:Dimension ")
        print(
            f"  {pi.label:<40} {len(wave_vars):>5} {n_dims:>5} "
            f"{len(sdmx_bytes) / 1024:>8.0f}K"
        )

    print(
        f"\n  Converted and validated {len(waves)} wave(s) in "
        f"{time.perf_counter() - t1:.1f}s"
    )
    print(f"  Output directory : {OUT_DIR}")

    # ---------------------------------------------------------------
    # Cross-quarter variable diff (first two waves)
    # ---------------------------------------------------------------
    if len(waves) >= 2:
        print("\nStep 3/3 : Comparing the first two waves…")
        pi_a, pi_b = waves[0], waves[1]
        names_a = {v.name for v in doc.variables_of(pi_a)}
        names_b = {v.name for v in doc.variables_of(pi_b)}
        only_a = sorted(names_a - names_b)
        only_b = sorted(names_b - names_a)

        print(f"\nVariable diff: {pi_a.label!r} vs {pi_b.label!r}")
        print(f"  Variables only in {pi_a.label!r}  ({len(only_a)} vars):")
        for name in only_a[:8]:
            print(f"    - {name}")
        if len(only_a) > 8:
            print(f"    … and {len(only_a) - 8} more")
        print(f"  Variables only in {pi_b.label!r}  ({len(only_b)} vars):")
        for name in only_b[:8]:
            print(f"    - {name}")
        if len(only_b) > 8:
            print(f"    … and {len(only_b) - 8} more")

    print("\nDone! / Terminé!")


if __name__ == "__main__":
    main()
