"""DDI-L 3.1, 3.2 and 3.3 DDIInstance files convert the same way.

The fixtures in ``tests/data`` are valid against the official DDI-L
schemas. They use the nested ``DDIInstance`` layout (schemes inside a
StudyUnit), not the Colectica ``FragmentInstance`` layout.
"""

from __future__ import annotations

from pathlib import Path

import pytest
from lxml import etree

from ddi2sdmx import convert
from tests.helpers import found

DATA = Path(__file__).parent / "data"
STR = "{http://www.sdmx.org/resources/sdmxml/schemas/v3_0/structure}"
COM = "{http://www.sdmx.org/resources/sdmxml/schemas/v3_0/common}"


@pytest.mark.parametrize("version", ["31", "32", "33"])
def test_ddiinstance_converts(version: str) -> None:
    """Variables, codelists, questions and roles come through for each version."""
    result = convert(DATA / f"ddi{version}_instance.xml", validate=True)
    root = etree.fromstring(result.sdmx_bytes)

    assert result.stats.ddi_version == f"{version[0]}.{version[1]}"
    assert [d.get("id") for d in root.iter(f"{STR}Dimension")] == ["PROV", "GENHLTH"]
    assert [a.get("id") for a in root.iter(f"{STR}Attribute")] == ["AGE"]
    assert result.stats.n_questions_linked == 1

    health = root.find(f".//{STR}Codelist[@id='CL_HEALTH_RATING']")
    assert health is not None
    assert [c.findtext(f"{COM}Name") for c in health.iter(f"{STR}Code")] == [
        "Good",
        "Poor",
    ]
    age = root.find(f".//{STR}Attribute[@id='AGE']//{STR}TextFormat")
    assert age is not None
    assert age.get("textType") == "Decimal"
    dsd = root.find(f".//{STR}DataStructure")
    assert dsd is not None
    assert dsd.get("agencyID") == "ca.example"
    assert dsd.findtext(f"{COM}Name") == "Example Health Survey 2025"


def test_hierarchical_codes_keep_their_parent() -> None:
    """Nested DDI-L codes become SDMX codes with a Parent."""
    root = etree.fromstring(convert(DATA / "ddi33_instance.xml").sdmx_bytes)
    geo = root.find(f".//{STR}Codelist[@id='CL_GEOGRAPHY']")
    assert geo is not None
    parents = {c.get("id"): c.findtext(f"{STR}Parent") for c in geo.iter(f"{STR}Code")}
    assert parents == {"E": None, "12": "E", "24": "E"}


def test_ids_do_not_depend_on_language() -> None:
    """The same file gives the same IDs whatever the output language."""
    ids = []
    for lang in ("en", "fr", ["fr", "en"]):
        root = etree.fromstring(
            convert(DATA / "ddi33_instance.xml", lang=lang).sdmx_bytes
        )
        ids.append(sorted(found(e.get("id")) for e in root.iter() if e.get("id")))
    assert ids[0] == ids[1] == ids[2]
    assert "CL_GEOGRAPHY" in ids[0]


def test_ids_drop_accents() -> None:
    """IDs built from accented text use plain letters."""
    from ddi2sdmx.transform.id_utils import cl_id, code_id, ncname_id

    assert ncname_id("Géographie") == "GEOGRAPHIE"
    assert cl_id("Côte de santé") == "CL_COTE_DE_SANTE"
    assert code_id("é1") == "e1"


def test_iter_objects_yields_outermost_only(tmp_path: Path) -> None:
    """A wanted object nested inside another wanted object is not split out."""
    from ddi2sdmx.parser.detect import build_ns
    from ddi2sdmx.parser.fragments import iter_objects

    nested = tmp_path / "nested.xml"
    nested.write_text(
        '<FragmentInstance xmlns="ddi:instance:3_3" xmlns:r="ddi:reusable:3_3"'
        ' xmlns:pi="ddi:physicalinstance:3_3" xmlns:l="ddi:logicalproduct:3_3">'
        "<Fragment><pi:PhysicalInstance><r:ID>PI</r:ID>"
        "<l:DataRelationship><r:ID>DR</r:ID></l:DataRelationship>"
        "</pi:PhysicalInstance></Fragment></FragmentInstance>",
        encoding="utf-8",
    )
    ns = build_ns("3.3")
    both = [
        t for t, _ in iter_objects(nested, ns, {"PhysicalInstance", "DataRelationship"})
    ]
    assert both == ["PhysicalInstance"]
    alone = [t for t, _ in iter_objects(nested, ns, {"DataRelationship"})]
    assert alone == ["DataRelationship"]


def test_detection_gives_up_on_large_non_ddi_files(tmp_path: Path) -> None:
    """A big XML file with no DDI namespace is rejected without reading it all."""
    from ddi2sdmx.exceptions import Ddi2SdmxError
    from ddi2sdmx.parser.detect import detect_ddi_version

    f = tmp_path / "big.xml"
    f.write_text("<root>" + "<row/>" * 5000 + "</root>", encoding="utf-8")
    with pytest.raises(Ddi2SdmxError, match="Unrecognised"):
        detect_ddi_version(f)
