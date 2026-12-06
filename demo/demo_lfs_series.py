"""Ireland Labour Force Survey — Series overview demo.

This script reads the real Ireland LFS DDI-L series file and produces:
- A printed summary of all survey waves (physical instances).
- One combined SDMX 3.0 DSD covering all variables from the full series.
- A PROV-O Turtle provenance file.

Run from the repo root:

    python demo/demo_lfs_series.py

---

Démonstration du survol de la série de l'Enquête sur la population
active (LFS) irlandaise.

Ce script lit le fichier de série DDI-L réel de l'EPA irlandaise et produit :
- Un résumé imprimé de toutes les vagues d'enquête.
- Une DSD SDMX 3.0 combinée couvrant toutes les variables de la série complète.
- Un fichier de provenance PROV-O Turtle.

Exécuter depuis la racine du dépôt :

    python demo/demo_lfs_series.py
"""

from __future__ import annotations

import sys
import time
from pathlib import Path

# Allow running from the repo root without installing the package
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from ddi2sdmx.parser.detect import build_ns, detect_ddi_version
from ddi2sdmx.parser.physical import (
    parse_all_physical_instances,
    parse_data_relationships,
)
from ddi2sdmx.parser.variable import parse_categories, parse_codelists, parse_variables
from ddi2sdmx.provenance.prov_builder import build_provenance
from ddi2sdmx.transform.sdmx_builder import build_sdmx_xml

DEMO_DIR = Path(__file__).parent
SERIES_FILE = DEMO_DIR / "Ireland_LFS_Series.xml"
OUT_SDMX = DEMO_DIR / "LFS_series_DSD.xml"
OUT_PROV = DEMO_DIR / "LFS_series_prov.ttl"
AGENCY = "IE_CSO"
DSD_ID = "LFS_SERIES_DSD"


def main() -> None:
    """Run the LFS series overview demo.

    ---

    Exécuter la démonstration du survol de la série LFS.
    """
    if not SERIES_FILE.exists():
        print(f"ERROR: {SERIES_FILE} not found.", file=sys.stderr)
        print("Make sure the file is in the demo/ directory.", file=sys.stderr)
        sys.exit(1)

    print("=" * 65)
    print("Ireland Labour Force Survey — DDI-L Series Demo")
    print("Enquête sur la population active irlandaise — Démo DDI-L")
    print("=" * 65)
    size_mb = SERIES_FILE.stat().st_size / 1e6
    print(f"\nSource file : {SERIES_FILE.name} ({size_mb:.1f} MB)")

    t0 = time.perf_counter()
    version = detect_ddi_version(SERIES_FILE)
    ns = build_ns(version)
    print(f"DDI-L version: {version}")

    print("\nParsing physical instances (survey waves)…")
    instances = parse_all_physical_instances(SERIES_FILE, ns)
    drs = parse_data_relationships(SERIES_FILE, ns)

    print(f"  Found {len(instances)} physical instances (survey waves)")
    print(f"  Found {len(drs)} data relationships")

    print("\nSurvey waves / Vagues d'enquête")
    print(f"  {'Label':<45} {'Variables':>9}")
    print(f"  {'-' * 45} {'-' * 9}")
    for pi in instances:
        var_ids = {
            v
            for dr_id in pi.dr_ref_ids
            if dr_id in drs
            for v in drs[dr_id].variable_refs
        }
        print(f"  {pi.label:<45} {len(var_ids):>9}")

    print("\nParsing all variables and codelists from the full series…")
    print("(This streams through a 63 MB file — may take 10-30 seconds.)")
    t1 = time.perf_counter()
    cat_labels = parse_categories(SERIES_FILE, ns)
    variables = parse_variables(SERIES_FILE, ns)
    codelists = parse_codelists(SERIES_FILE, ns, cat_labels)
    t2 = time.perf_counter()

    n_code = sum(
        1 for v in variables if v.representation_type == "Code" and v.codelist_ref
    )
    n_num = sum(1 for v in variables if v.representation_type == "Numeric")
    n_text = len(variables) - n_code - n_num

    print("\nSeries totals / Totaux de la série")
    print(f"  Variables       : {len(variables):>6}")
    print(f"    with codelist : {n_code:>6}  (→ SDMX dimensions)")
    print(f"    numeric       : {n_num:>6}  (→ SDMX attributes)")
    print(f"    text/other    : {n_text:>6}  (→ SDMX attributes)")
    print(f"  CodeLists       : {len(codelists):>6}")
    total_codes = sum(len(cl.codes) for cl in codelists)
    print(f"  Total codes     : {total_codes:>6}")
    print(f"  Parse time      : {t2 - t1:.1f}s")

    print("\nSample variables / Exemples de variables")
    for v in variables[:5]:
        print(f"  {v.name:<30} [{v.representation_type}]  {v.label}")

    # Use the label from the first PhysicalInstance as the DSD human-readable name.
    # The series agency and first-wave label make a better DSD name than the ID.
    first_pi_label = instances[0].label if instances else None

    print("\nBuilding SDMX 3.0 DSD for the full series…")
    t3 = time.perf_counter()
    sdmx_bytes = build_sdmx_xml(
        variables=variables,
        codelists=codelists,
        agency_id=AGENCY,
        dsd_id=DSD_ID,
        dsd_name=first_pi_label,
        lang="en",
        study_urn="urn:ddi:ie.cso:904d5679-df97-4750-af34-6e18b0557df8:13",
    )
    t4 = time.perf_counter()

    OUT_SDMX.write_bytes(sdmx_bytes)
    print(f"  Written → {OUT_SDMX.name}  ({len(sdmx_bytes) / 1e6:.1f} MB)")
    print(f"  Build time : {t4 - t3:.1f}s")

    print("\nBuilding PROV-O provenance graph…")
    t5 = time.perf_counter()
    prov_graph = build_provenance(
        variables=variables,
        codelists=codelists,
        agency_id=AGENCY,
        source_paths=[SERIES_FILE],
    )
    prov_ttl = prov_graph.serialize(format="turtle")
    OUT_PROV.write_text(prov_ttl, encoding="utf-8")
    t6 = time.perf_counter()
    print(f"  Written → {OUT_PROV.name}  ({len(prov_ttl) / 1e3:.0f} KB)")
    print(f"  Build time : {t6 - t5:.1f}s")

    total = time.perf_counter() - t0
    print(f"\nTotal time / Temps total : {total:.1f}s")
    print("\nOutput files / Fichiers de sortie")
    print(f"  {OUT_SDMX}")
    print(f"  {OUT_PROV}")
    print("\nDone! / Terminé!")


if __name__ == "__main__":
    main()
