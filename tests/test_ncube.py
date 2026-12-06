"""Aggregate tables (DDI-Codebook ``nCube``) become one DSD each.

The UNECE report on DDI and SDMX interoperability (2026), table 5, maps an
nCube to a data structure: its ``dmns`` give the dimensions in ``@rank``
order and its ``measure`` the measure. These tests pin how ddi2sdmx does
it, and that DDI-Codebook 2.6 is read like 2.5.
"""

from __future__ import annotations

import json
import re
import warnings
from pathlib import Path

import pytest
from click.testing import CliRunner
from lxml import etree

from ddi2sdmx import convert
from ddi2sdmx.cli import main
from ddi2sdmx.exceptions import Ddi2SdmxError
from ddi2sdmx.frontends import read_document
from ddi2sdmx.inspection import inspect_file, starter_config
from ddi2sdmx.model import decode_document, encode_document
from ddi2sdmx.parser.detect import detect_format
from ddi2sdmx.transform.cube import unit_multiplier

DATA = Path(__file__).parent / "data"
CUBES = DATA / "ddi_codebook25_ncube.xml"
CUBES_26 = DATA / "ddi_codebook26_ncube.xml"
STR = "{http://www.sdmx.org/resources/sdmxml/schemas/v3_0/structure}"
COM = "{http://www.sdmx.org/resources/sdmxml/schemas/v3_0/common}"
LANG = "{http://www.w3.org/XML/1998/namespace}lang"
COG = (
    "urn:sdmx:org.sdmx.infomodel.conceptscheme.Concept=SDMX:CROSS_DOMAIN_CONCEPTS(1.0)"
)
CL_UNIT_MULT = "urn:sdmx:org.sdmx.infomodel.codelist.Codelist=SDMX:CL_UNIT_MULT(1.0)"


def _with_cubes(tmp_path: Path, cubes: str) -> Path:
    """The fixture with its two nCubes replaced by ``cubes``."""
    text = CUBES.read_text(encoding="utf-8")
    start, end = text.index("    <nCube"), text.index("  </dataDscr>")
    path = tmp_path / "cubes.xml"
    path.write_text(text[:start] + cubes + text[end:], encoding="utf-8")
    return path


def _dsd(xml: bytes) -> etree._Element:
    found = etree.fromstring(xml).find(f".//{STR}DataStructure")
    assert found is not None
    return found


def _names(elem: etree._Element) -> dict[str, str]:
    return {n.get(LANG, ""): n.text or "" for n in elem.findall(f"{COM}Name")}


# --- Reading ---------------------------------------------------------------


def test_ncubes_are_read_with_dimensions_by_rank() -> None:
    """dmns are sorted by @rank; the first measure gives the method, unit
    and scale."""
    _fmt, doc = read_document(CUBES, "en")
    pop, age = doc.ncubes
    assert (pop.id, pop.name, pop.label) == (
        "NC_POP",
        "POP_SEX_REGION",
        "Population by sex and region",
    )
    assert pop.labels["fr"] == "Population selon le sexe et la région"
    assert pop.dimension_refs == ["V_SEX", "V_REGION", "V_YEAR"]
    assert (pop.measure_ref, pop.aggr_meth, pop.meas_unit, pop.scale) == (
        "V_POP",
        "sum",
        "persons",
        "thousands",
    )
    assert pop.line > 0
    assert (age.dimension_refs, age.aggr_meth, age.scale) == (["V_SEX"], "average", "")


def test_unranked_dimensions_follow_ranked_ones(tmp_path: Path) -> None:
    """A dmns without a numeric rank comes after the ranked ones, in file
    order; one without a varRef is left out. "other" takes otherAggrMeth."""
    path = _with_cubes(
        tmp_path,
        '    <nCube name="T">\n'
        '      <dmns varRef="V_REGION"/>\n'
        '      <dmns rank="x" varRef="V_YEAR"/>\n'
        '      <dmns rank="1"/>\n'
        '      <dmns rank="1" varRef="V_SEX"/>\n'
        '      <measure varRef="V_POP" aggrMeth="other" otherAggrMeth="weighted"/>\n'
        '      <measure varRef="V_AGE"/>\n'
        "    </nCube>\n",
    )
    _fmt, doc = read_document(path)
    cube = doc.ncubes[0]
    assert (cube.id, cube.label) == ("T", "T")
    assert cube.dimension_refs == ["V_SEX", "V_REGION", "V_YEAR"]
    assert (cube.aggr_meth, cube.other_measures) == ("weighted", ["V_AGE"])


def test_ncube_without_id_or_measure(tmp_path: Path) -> None:
    """An nCube with neither ID nor name is numbered; with no measure it
    has no method, unit or scale."""
    path = _with_cubes(tmp_path, '    <nCube><dmns varRef="V_SEX"/></nCube>\n')
    _fmt, doc = read_document(path)
    cube = doc.ncubes[0]
    assert (cube.id, cube.measure_ref, cube.aggr_meth, cube.scale) == (
        "ncube-1",
        "",
        "",
        "",
    )


def test_ncubes_survive_the_json_round_trip() -> None:
    """The batch cache and the sandbox send nCubes along with the rest."""
    _fmt, doc = read_document(CUBES)
    data = json.loads(encode_document(doc))
    assert decode_document(data).ncubes == doc.ncubes
    del data["ncubes"]  # as a reader without nCube support sends it
    assert decode_document(data).ncubes == []


# --- Converting --------------------------------------------------------------


def test_ncube_becomes_a_dsd() -> None:
    """Dimensions by rank, a temporal one as TIME_PERIOD, OBS_VALUE named
    after the measure, and the measure's unit, method and scale as
    attributes; the DSD is named after the table."""
    result = convert(CUBES, ncube="NC_POP", lang=["en", "fr"], validate=True)
    dsd = _dsd(result.sdmx_bytes)
    assert dsd.get("id") == "POP_SEX_REGION"
    assert _names(dsd) == {
        "en": "Population by sex and region",
        "fr": "Population selon le sexe et la région",
    }
    dims = [d.get("id") for d in dsd.iter(f"{STR}Dimension")]
    assert dims == ["SEX", "REGION"]
    assert dsd.find(f".//{STR}TimeDimension") is not None
    attrs = {
        a.get("id"): a.findtext(f"{STR}ConceptIdentity")
        for a in dsd.iter(f"{STR}Attribute")
    }
    assert list(attrs) == ["UNIT_MEASURE", "AGGR_METH", "UNIT_MULT"]
    assert attrs["UNIT_MEASURE"] == f"{COG}.UNIT_MEASURE"
    assert attrs["UNIT_MULT"] == f"{COG}.UNIT_MULT"
    assert (attrs["AGGR_METH"] or "").endswith("CS_POP_SEX_REGION(1.0.0).AGGR_METH")
    mult = next(a for a in dsd.iter(f"{STR}Attribute") if a.get("id") == "UNIT_MULT")
    assert mult.findtext(f".//{STR}Enumeration") == CL_UNIT_MULT

    root = etree.fromstring(result.sdmx_bytes)
    concepts = {c.get("id"): c for c in root.iter(f"{STR}Concept")}
    assert _names(concepts["OBS_VALUE"]) == {"en": "Population", "fr": "Population"}
    assert _names(concepts["TIME_PERIOD"])["en"] == "Reference year"
    codes = {
        cl.get("id"): [c.get("id") for c in cl.iter(f"{STR}Code")]
        for cl in root.iter(f"{STR}Codelist")
    }
    assert codes["CL_UNIT_MEASURE"] == ["persons"]
    assert codes["CL_AGGR_METH"] == ["sum"]
    assert "CL_UNIT_MULT" not in codes  # SDMX's own is used
    method = next(c for c in root.iter(f"{STR}Code") if c.get("id") == "sum")
    assert _names(method) == {"en": "Sum", "fr": "Somme"}
    assert result.settings["ncube"] == "NC_POP"
    assert (result.stats.n_dimensions, result.stats.n_attributes) == (3, 3)


@pytest.mark.parametrize("fmt", ["sdmx-ml-2.1", "sdmx-json-2.0"])
def test_ncube_dsd_in_other_formats(fmt: str) -> None:
    """The other writers give the same table, valid against their schema."""
    result = convert(CUBES, ncube="NC_POP", output_format=fmt, validate=True)
    text = result.sdmx_bytes.decode()
    assert "UNIT_MULT" in text
    assert "Population" in text


def test_ncube_is_found_by_name_or_label_ignoring_case() -> None:
    """Like a wave, a table is chosen by ID, else by name or label."""
    by_name = convert(CUBES, ncube="age_sex")
    by_label = convert(CUBES, ncube="ÂGE MOYEN SELON LE SEXE")
    assert _dsd(by_name.sdmx_bytes).get("id") == "AGE_SEX"
    assert _dsd(by_label.sdmx_bytes).get("id") == "AGE_SEX"
    attrs = [a.get("id") for a in _dsd(by_name.sdmx_bytes).iter(f"{STR}Attribute")]
    assert attrs == ["UNIT_MEASURE", "AGGR_METH"]  # no scale, no UNIT_MULT


def test_ncube_choices_win_over_defaults() -> None:
    """dsd_id, a reuse given and time_dimension still apply to a table."""
    result = convert(
        CUBES,
        ncube="NC_AGE",
        dsd_id="MEAN_AGE",
        time_dimension=True,
        reuse_concepts={"AGGR_METH": "SDMX:CROSS_DOMAIN_CONCEPTS(1.0).OBS_STATUS"},
        validate=True,
    )
    dsd = _dsd(result.sdmx_bytes)
    assert dsd.get("id") == "MEAN_AGE"
    assert dsd.find(f".//{STR}TimeDimension") is not None
    method = next(a for a in dsd.iter(f"{STR}Attribute") if a.get("id") == "AGGR_METH")
    assert (method.findtext(f"{STR}ConceptIdentity") or "").endswith(".OBS_STATUS")


def test_ncube_with_a_mapping_keeps_its_dimensions(tmp_path: Path) -> None:
    """A mapping's dimension rules are left out, with a warning; its reuse
    rules still apply to the table's variables."""
    rules = tmp_path / "rules.toml"
    rules.write_text(
        '[[rule]]\nwhen.name = "REGION"\nrole = "dimension"\n'
        'concept = "SDMX:CROSS_DOMAIN_CONCEPTS(1.0).TITLE"\n',
        encoding="utf-8",
    )
    with pytest.warns(UserWarning, match="gives the dimensions"):
        result = convert(CUBES, ncube="NC_POP", mapping=rules, validate=True)
    dsd = _dsd(result.sdmx_bytes)
    assert [d.get("id") for d in dsd.iter(f"{STR}Dimension")] == ["SEX", "REGION"]
    region = next(d for d in dsd.iter(f"{STR}Dimension") if d.get("id") == "REGION")
    assert (region.findtext(f"{STR}ConceptIdentity") or "").endswith(".TITLE")


def test_scale_that_is_not_a_power_of_ten(tmp_path: Path) -> None:
    """A scale SDMX has no multiplier for is left out, with a warning; an
    aggregation method DDI does not list keeps its value as its name."""
    path = _with_cubes(
        tmp_path,
        '    <nCube ID="T"><dmns varRef="V_SEX"/>'
        '<measure varRef="V_POP" aggrMeth="other" otherAggrMeth="trimmed" '
        'scale="per 100 persons"/></nCube>\n',
    )
    with pytest.warns(UserWarning, match="not a power of ten"):
        result = convert(path, ncube="T", validate=True)
    dsd = _dsd(result.sdmx_bytes)
    assert [a.get("id") for a in dsd.iter(f"{STR}Attribute")] == ["AGGR_METH"]
    root = etree.fromstring(result.sdmx_bytes)
    code = next(c for c in root.iter(f"{STR}Code") if c.get("id") == "trimmed")
    assert _names(code) == {"en": "trimmed"}


def test_ncube_without_measure_keeps_obs_value(tmp_path: Path) -> None:
    """With no measure, OBS_VALUE keeps its usual name and there are no
    attributes; the label falls back to the ID."""
    path = _with_cubes(tmp_path, '    <nCube ID="T"><dmns varRef="V_SEX"/></nCube>\n')
    result = convert(path, ncube="T", validate=True)
    dsd = _dsd(result.sdmx_bytes)
    assert dsd.get("id") == "T"
    assert dsd.find(f"{COM}Name") is not None
    assert list(dsd.iter(f"{STR}Attribute")) == []
    root = etree.fromstring(result.sdmx_bytes)
    obs = next(c for c in root.iter(f"{STR}Concept") if c.get("id") == "OBS_VALUE")
    assert _names(obs)["en"] == "Observation value"


@pytest.mark.parametrize(
    ("scale", "code"),
    [
        ("1", "0"),
        ("10", "1"),
        ("1000", "3"),
        ("1,000,000", "6"),
        ("1e9", "9"),
        ("Thousands", "3"),
        (" tens  of thousands ", "4"),
        ("billion", "9"),
        ("100000", None),  # 10^5: SDMX's CL_UNIT_MULT has no code
        ("0.001", None),
        ("5000", None),
        ("-1000", None),
        ("per 100 persons", None),
        ("NaN", None),
    ],
)
def test_unit_multiplier(scale: str, code: str | None) -> None:
    """A scale becomes the power of ten SDMX's CL_UNIT_MULT has a code for."""
    assert unit_multiplier(scale) == code


# --- Choosing ----------------------------------------------------------------


def test_without_ncube_the_tables_are_named() -> None:
    """A file with tables still converts as before, with a warning naming
    them."""
    with pytest.warns(UserWarning, match=r"2 aggregate tables \(nCube\): NC_POP"):
        result = convert(CUBES)
    assert "ncube" not in result.settings


@pytest.mark.parametrize(
    ("kwargs", "message"),
    [
        ({"ncube": "nope"}, "'nope' is not an nCube in this file"),
        ({"ncube": "NC_POP", "dimensions": ["SEX"]}, "leave out --physical-instance"),
        ({"ncube": "NC_POP", "physical_instance": "codebook"}, "physical_instance"),
    ],
)
def test_ncube_errors(kwargs: dict[str, object], message: str) -> None:
    """An unknown table, or a table with a wave or dimensions, is refused."""
    with pytest.raises(Ddi2SdmxError, match=re.escape(message)):
        convert(CUBES, **kwargs)  # type: ignore[arg-type]


def test_ncube_needs_tables_dimensions_and_known_variables(tmp_path: Path) -> None:
    """A file without tables, a table without dimensions, and a table that
    names an unknown variable are refused; several measures warn."""
    with pytest.raises(Ddi2SdmxError, match="has no aggregate table"):
        convert(DATA / "ddi_codebook25.xml", ncube="T")
    empty = _with_cubes(
        tmp_path, '    <nCube ID="T"><measure varRef="V_POP"/></nCube>\n'
    )
    with pytest.raises(Ddi2SdmxError, match="nCube T has no dimension"):
        convert(empty, ncube="T")
    for cube, role in [
        ('<dmns varRef="V_SEX"/><dmns varRef="V_GONE"/>', "as a dimension"),
        ('<dmns varRef="V_SEX"/><measure varRef="V_GONE"/>', "as its measure"),
    ]:
        path = _with_cubes(tmp_path, f'    <nCube ID="T">{cube}</nCube>\n')
        with pytest.raises(Ddi2SdmxError, match=f"names V_GONE {role}"):
            convert(path, ncube="T")
    two = _with_cubes(
        tmp_path,
        '    <nCube ID="T"><dmns varRef="V_SEX"/><measure varRef="V_POP"/>'
        '<measure varRef="V_AGE"/></nCube>\n',
    )
    with pytest.warns(UserWarning, match="only the first, V_POP, becomes OBS_VALUE"):
        convert(two, ncube="T")


def test_ambiguous_label_lists_the_tables(tmp_path: Path) -> None:
    """Two tables with the same label must be chosen by ID."""
    path = _with_cubes(
        tmp_path,
        '    <nCube ID="A"><labl>Same</labl><dmns varRef="V_SEX"/></nCube>\n'
        '    <nCube ID="B"><labl>Same</labl><dmns varRef="V_SEX"/></nCube>\n',
    )
    with pytest.raises(Ddi2SdmxError, match="matches several nCubes"):
        convert(path, ncube="same")
    assert _dsd(convert(path, ncube="B").sdmx_bytes).get("id") == "B"


# --- Provenance --------------------------------------------------------------


def test_provenance_leads_back_to_the_ncube(tmp_path: Path) -> None:
    """The attributes and their codes derive from the nCube; OBS_VALUE
    derives from the measure variable."""
    prov = tmp_path / "prov.ttl"
    convert(CUBES, ncube="NC_POP", output_prov=prov)
    text = prov.read_text(encoding="utf-8")
    assert 'ddi2sdmx:ddiId "NC_POP"' in text
    unit_mult = (
        "<urn:sdmx:org.sdmx.infomodel.datastructure.DataAttribute="
        "ca.example:POP_SEX_REGION(1.0.0).UNIT_MULT> a prov:Entity ;\n"
        "    prov:wasDerivedFrom ddi2sdmx:ddi_NCube_NC_POP"
    )
    assert unit_mult in text
    code = (
        "<urn:sdmx:org.sdmx.infomodel.codelist.Code=SDMX:CL_UNIT_MULT(1.0).3> "
        "a prov:Entity ;\n    prov:wasDerivedFrom ddi2sdmx:ddi_NCube_NC_POP"
    )
    assert code in text
    obs = (
        "CS_POP_SEX_REGION(1.0.0).OBS_VALUE> a prov:Entity ;\n"
        "    prov:wasDerivedFrom ddi2sdmx:ddi_Variable_V_POP"
    )
    assert obs in text
    assert "codelist_NC_POP" not in text  # made by ddi2sdmx, not read


# --- Inspecting --------------------------------------------------------------


def test_inspect_lists_tables_and_a_table_s_components(tmp_path: Path) -> None:
    """inspect lists the tables; with ncube, its components are the ones
    convert writes, the measure included."""
    info = inspect_file(CUBES)
    assert [(t.id, t.dimensions, t.measure) for t in info.tables] == [
        ("NC_POP", ["SEX", "REGION", "REF_YEAR"], "POP"),
        ("NC_AGE", ["SEX"], "MEAN_AGE"),
    ]
    assert (info.tables[0].aggregation, info.tables[0].unit) == ("sum", "persons")
    assert info.table == ""
    chosen = inspect_file(CUBES, ncube="NC_POP")
    assert chosen.table == "NC_POP"
    assert [(c.id, c.role) for c in chosen.components] == [
        ("TIME_PERIOD", "time"),
        ("SEX", "dimension"),
        ("REGION", "dimension"),
        ("UNIT_MEASURE", "attribute"),
        ("AGGR_METH", "attribute"),
        ("UNIT_MULT", "attribute"),
        ("OBS_VALUE", "measure"),
    ]
    with pytest.raises(Ddi2SdmxError, match="leave out --physical-instance"):
        inspect_file(CUBES, physical_instance="codebook", ncube="NC_POP")

    listed = starter_config(info, tmp_path / "c.toml")
    assert '# ncube = "NC_POP"  # Population by sex and region (3 dimensions)' in listed
    assert '# ncube = "NC_AGE"  # Mean age by sex (1 dimension)' in listed
    assert '  # "SEX",  # Sex (2 codes)' in listed
    config = tmp_path / "chosen.toml"
    config.write_text(starter_config(chosen, config), encoding="utf-8")
    text = config.read_text(encoding="utf-8")
    assert 'ncube = "NC_POP"  # it gives the dimensions' in text
    assert "dimensions" not in text.replace("it gives the dimensions", "")
    result = CliRunner().invoke(main, ["convert", "--config", str(config)])
    assert result.exit_code == 0, result.output
    assert (tmp_path / "ddi_codebook25_ncube_DSD.xml").exists()


def test_cli_inspect_and_convert_with_ncube(tmp_path: Path) -> None:
    """--ncube works on inspect and convert; inspect prints the tables."""
    runner = CliRunner()
    listed = runner.invoke(main, ["inspect", str(CUBES)])
    assert listed.exit_code == 0, listed.output
    assert "Aggregate tables (2) — use with --ncube" in listed.output
    assert "NC_POP                      3  POP              Population by sex" in (
        listed.output
    )
    shown = runner.invoke(main, ["inspect", str(CUBES), "--ncube", "NC_POP"])
    assert shown.exit_code == 0, shown.output
    assert "Components (7, 2 dimensions of NC_POP)" in shown.output
    assert "  measure   POP " in shown.output
    out = tmp_path / "dsd.xml"
    done = runner.invoke(
        main,
        [
            *("convert", "--physical", str(CUBES), "--ncube", "NC_AGE"),
            *("--output-sdmx", str(out), "--validate"),
        ],
    )
    assert done.exit_code == 0, done.output
    assert _dsd(out.read_bytes()).get("id") == "AGE_SEX"
    bad = runner.invoke(main, ["inspect", str(CUBES), "--ncube", "nope"])
    assert bad.exit_code == 1
    assert "'nope' is not an nCube" in bad.output


def test_cli_mapping_with_ncube(tmp_path: Path) -> None:
    """mapping tries the rules on the table's variables, and says that
    convert leaves out the dimension rules."""
    rules = tmp_path / "rules.toml"
    rules.write_text(
        '[[rule]]\nwhen.name = "SEX"\nrole = "dimension"\n', encoding="utf-8"
    )
    runner = CliRunner()
    done = runner.invoke(
        main, ["mapping", str(rules), "--physical", str(CUBES), "--ncube", "NC_AGE"]
    )
    assert done.exit_code == 0, done.output
    assert "SEX" in done.output
    assert "MEAN_AGE" in done.output
    assert "REGION" not in done.output
    assert "convert leaves out the dimension rules" in done.output
    both = runner.invoke(
        main,
        [
            *("mapping", str(rules), "--physical", str(CUBES), "--ncube", "NC_AGE"),
            *("--physical-instance", "codebook"),
        ],
    )
    assert both.exit_code == 1
    assert "leave out --physical-instance" in both.output


# --- DDI-Codebook 2.6 ----------------------------------------------------------


def test_codebook_26_is_read_like_25() -> None:
    """The 2.6 namespace is recognised and converts to the same DSD."""
    assert detect_format(CUBES_26) == ("ddi-codebook", "2.6")
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        old = convert(CUBES, ncube="NC_POP", prepared=None, canonical=True)
        new = convert(CUBES_26, ncube="NC_POP", prepared=None, canonical=True)
    assert new.stats.input_format == "DDI-Codebook"
    assert new.stats.ddi_version == "2.6"
    assert _dsd(new.sdmx_bytes).get("id") == _dsd(old.sdmx_bytes).get("id")


def test_codebook_26_cannot_be_checked_against_a_schema() -> None:
    """No DDI-Codebook 2.6 schema is bundled, so --validate-input says so
    instead of checking against the 2.5 one."""
    with pytest.raises(Ddi2SdmxError, match=r"no DDI-Codebook 2\.6 schema is bundled"):
        convert(CUBES_26, ncube="NC_POP", validate_input=True)
    convert(CUBES, ncube="NC_POP", validate_input=True)  # 2.5 is checked
