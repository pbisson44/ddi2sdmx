"""Run the Labour Force Survey demo programmatically.

This script shows how to call :func:`ddi2sdmx.convert` directly from
Python using the bundled example files. It is the same as running
``ddi2sdmx demo`` from the command line.

Run it with:

.. code-block:: bash

    python -m ddi2sdmx.examples.run_lfs_demo

---

Exécute la démo du sondage sur la population active par programme.

Ce script montre comment appeler :func:`ddi2sdmx.convert` directement
depuis Python en utilisant les fichiers d'exemple fournis.

Exécutez avec :

.. code-block:: bash

    python -m ddi2sdmx.examples.run_lfs_demo
"""

from __future__ import annotations

import tempfile
from importlib.resources import files
from pathlib import Path

from ddi2sdmx import convert

__all__: list[str] = []  # internal module: nothing here is public API


def main() -> None:
    """Run the LFS demo and print a conversion summary.

    Writes LFS_DSD.xml and LFS_provenance.ttl to the current
    working directory.

    ---

    Exécute la démo LFS et affiche un résumé de la conversion.

    Écrit LFS_DSD.xml et LFS_provenance.ttl dans le répertoire courant.
    """
    lfs_pkg = files("ddi2sdmx.examples.lfs")
    lfs_xml = lfs_pkg / "LFS.xml"
    irl_xml = lfs_pkg / "Ireland_LabourSurvey.xml"

    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = Path(tmpdir)
        lfs_path = tmp / "LFS.xml"
        irl_path = tmp / "Ireland_LabourSurvey.xml"
        lfs_path.write_bytes(lfs_xml.read_bytes())
        irl_path.write_bytes(irl_xml.read_bytes())

        result = convert(
            physical_path=lfs_path,
            questionnaire_path=irl_path,
            agency_id="IE_CSO",
            dsd_id="DSD_LFS_DEMO",
            output_sdmx=Path.cwd() / "LFS_DSD.xml",
            output_prov=Path.cwd() / "LFS_provenance.ttl",
            lang="en",
        )

    print("=== ddi2sdmx Labour Force Survey Demo ===")
    print()
    print(result.stats)
    print()
    print(f"SDMX DSD written to  : {Path.cwd() / 'LFS_DSD.xml'}")
    print(f"Provenance written to: {Path.cwd() / 'LFS_provenance.ttl'}")
    if result.prov_graph is not None:
        print(f"Provenance triples   : {len(result.prov_graph)}")


if __name__ == "__main__":
    main()
