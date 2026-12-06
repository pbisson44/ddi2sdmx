"""Every output format carries the same, valid content."""

from __future__ import annotations

import copy
import json
import re
import warnings
from pathlib import Path

import pytest
from click.testing import CliRunner
from lxml import etree

from ddi2sdmx import convert
from ddi2sdmx.backends import BACKENDS, get_backend, validate_output
from ddi2sdmx.cli import main
from ddi2sdmx.exceptions import Ddi2SdmxError
from ddi2sdmx.transform.validate import json_errors, structure_errors_ml21
from tests.helpers import found

DATA = Path(__file__).parent / "data"
FIXTURES = [
    (DATA / "series_two_waves.xml", "pi-2025"),
    (DATA / "ddi31_instance.xml", None),
    (DATA / "ddi32_instance.xml", None),
    (DATA / "ddi33_instance.xml", None),
    (DATA / "ddi_codebook25.xml", "F2025"),
]
FORMATS = list(BACKENDS)
S21 = "{http://www.sdmx.org/resources/sdmxml/schemas/v2_1/structure}"
S30 = "{http://www.sdmx.org/resources/sdmxml/schemas/v3_0/structure}"


def _convert(path: Path, wave: str | None, fmt: str, **kwargs: object) -> bytes:
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        result = convert(
            path,
            physical_instance=wave,
            lang=["en", "fr"],
            time_dimension=True,
            dataflow=True,
            study_urn="urn:example:study",
            output_format=fmt,
            validate=True,
            **kwargs,  # type: ignore[arg-type]
        )
    return result.sdmx_bytes


@pytest.mark.parametrize("fmt", FORMATS)
@pytest.mark.parametrize(
    ("path", "wave"), FIXTURES, ids=lambda p: getattr(p, "name", p)
)
def test_every_fixture_is_valid_in_every_format(
    path: Path, wave: str | None, fmt: str
) -> None:
    """convert(validate=True) checks against the format's official schema."""
    data = _convert(path, wave, fmt)
    validate_output(data, fmt)  # and again, explicitly


def _content(data: bytes, fmt: str) -> dict[str, object]:
    """Codelists with their codes, and the DSD components, by format."""
    if fmt == "sdmx-json-2.0":
        msg = json.loads(data)
        content = msg["data"]
        dsd = content["dataStructures"][0]["dataStructureComponents"]
        return {
            "id": msg["meta"]["id"],
            "codelists": {
                cl["id"]: [c["id"] for c in cl["codes"]] for cl in content["codelists"]
            },
            "dimensions": [d["id"] for d in dsd["dimensionList"]["dimensions"]],
            "attributes": [
                a["id"] for a in dsd.get("attributeList", {}).get("attributes", [])
            ],
            "french": sorted(
                c["names"]["fr"]
                for cs in content["conceptSchemes"]
                for c in cs["concepts"]
                if "fr" in c["names"]
            ),
        }
    ns = S30 if fmt == "sdmx-ml-3.0" else S21
    root = etree.fromstring(data)
    lang = "{http://www.w3.org/XML/1998/namespace}lang"
    return {
        "id": root.findtext(".//{*}Header/{*}ID"),
        "codelists": {
            cl.get("id"): [c.get("id") for c in cl.findall(f"{ns}Code")]
            for cl in root.iter(f"{ns}Codelist")
        },
        "dimensions": [d.get("id") for d in root.iter(f"{ns}Dimension")],
        "attributes": [a.get("id") for a in root.iter(f"{ns}Attribute")],
        "french": sorted(
            n.text or ""
            for c in root.iter(f"{ns}Concept")
            for n in c.findall("{*}Name")
            if n.get(lang) == "fr"
        ),
    }


@pytest.mark.parametrize(
    ("path", "wave"), FIXTURES, ids=lambda p: getattr(p, "name", p)
)
def test_formats_carry_the_same_content(path: Path, wave: str | None) -> None:
    """Same codelists, codes, components, French names and message ID."""
    contents = [_content(_convert(path, wave, fmt), fmt) for fmt in FORMATS]
    assert contents[0] == contents[1] == contents[2]


def test_sdmx1_reads_the_21_output() -> None:
    """An independent library loads the SDMX-ML 2.1 DSD with its dimensions."""
    sdmx = pytest.importorskip("sdmx")
    import io

    data = _convert(DATA / "series_two_waves.xml", "pi-2025", "sdmx-ml-2.1")
    msg = sdmx.read_sdmx(io.BytesIO(data), format="XML")
    dsd = next(iter(msg.structure.values()))
    assert [d.id for d in dsd.dimensions] == ["SEX", "REGION", "TIME_PERIOD"]


def test_broken_outputs_are_caught() -> None:
    """Schema and reference problems are reported for 2.1 and JSON."""
    good = _convert(DATA / "series_two_waves.xml", "pi-2025", "sdmx-json-2.0")
    msg = json.loads(good)
    del msg["data"]["codelists"][0]["name"]
    assert json_errors(json.dumps(msg).encode())
    msg = json.loads(good)
    dims = msg["data"]["dataStructures"][0]["dataStructureComponents"]
    dims["dimensionList"]["dimensions"][0]["localRepresentation"]["enumeration"] = (
        "urn:sdmx:org.sdmx.infomodel.codelist.Codelist=X:NOPE(1.0.0)"
    )
    assert any(
        "unresolved codelist" in p for p in json_errors(json.dumps(msg).encode())
    )
    assert json_errors(b"{not json") == [
        "not valid JSON: Expecting property name enclosed in double quotes: "
        "line 1 column 2 (char 1)"
    ]

    ml21 = _convert(DATA / "series_two_waves.xml", "pi-2025", "sdmx-ml-2.1")
    root = etree.fromstring(ml21)
    codelist = next(root.iter(f"{S21}Codelist"))
    codelist.append(copy.copy(found(codelist.find(f"{S21}Code"))))
    assert any("appears 2 times" in p for p in structure_errors_ml21(root))
    with pytest.raises(Ddi2SdmxError, match="SDMX validation failed"):
        validate_output(etree.tostring(root), "sdmx-ml-2.1")
    with pytest.raises(Ddi2SdmxError, match="not well-formed"):
        validate_output(b"<oops", "sdmx-ml-2.1")
    with pytest.raises(Ddi2SdmxError, match="DOCTYPE"):
        validate_output(b'<!DOCTYPE x [<!ENTITY a "x">]><x>&a;</x>', "sdmx-ml-2.1")


def test_unknown_format_is_named() -> None:
    """A wrong format name lists the right ones."""
    with pytest.raises(Ddi2SdmxError, match=re.escape("sdmx-json-2.0")):
        get_backend("csv")
    with pytest.raises(Ddi2SdmxError, match="Unknown output format"):
        convert(DATA / "series_two_waves.xml", output_format="csv")


def test_cli_format_flag_and_config(tmp_path: Path) -> None:
    """--format and the config key 'format' choose the output format."""
    out = tmp_path / "dsd.json"
    runner = CliRunner()
    args = ["convert", "--physical", str(DATA / "ddi_codebook25.xml")]
    result = runner.invoke(
        main, [*args, "--format", "sdmx-json-2.0", "--output-sdmx", str(out)]
    )
    assert result.exit_code == 0, result.output
    assert json.loads(out.read_text(encoding="utf-8"))["meta"]["schema"].endswith(
        ".json"
    )

    cfg = tmp_path / "conv.toml"
    cfg.write_text(
        f'physical = "{(DATA / "ddi_codebook25.xml").as_posix()}"\n'
        f'output_sdmx = "{out.as_posix()}"\n'
        'format = "sdmx-ml-2.1"\n'
        "validate = true\n",
        encoding="utf-8",
    )
    result = runner.invoke(main, ["convert", "--config", str(cfg)])
    assert result.exit_code == 0, result.output
    assert b"v2_1" in out.read_bytes()

    # The flag wins over the config.
    result = runner.invoke(
        main, ["convert", "--config", str(cfg), "--format", "sdmx-ml-3.0"]
    )
    assert result.exit_code == 0, result.output
    assert b"v3_0" in out.read_bytes()

    cfg.write_text('physical = "x.xml"\nformat = "csv"\n', encoding="utf-8")
    result = runner.invoke(main, ["convert", "--config", str(cfg)])
    assert result.exit_code == 1
    assert "sdmx-json-2.0" in result.stderr


@pytest.mark.slow
def test_all_ireland_waves_in_other_formats() -> None:
    """All 22 waves of the real Ireland LFS series validate in 2.1 and JSON.

    The file is read once; each wave then goes through the same steps
    as convert().
    """
    from ddi2sdmx.backends.structure import resolve_structure
    from ddi2sdmx.frontends import read_document
    from ddi2sdmx.passes import enrich_variables, select_wave
    from ddi2sdmx.transform.sdmx_builder import plan_structure

    series = Path(__file__).parents[1] / "demo" / "Ireland_LFS_Series.xml"
    if not series.exists():
        pytest.skip("demo series file not present")
    _fmt, doc = read_document(series, "en")
    assert len(doc.physical_instances) == 22
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        for wave in doc.physical_instances:
            selection = select_wave(doc, wave.id, series.name)
            enrich_variables(selection.variables, doc.concepts, doc.questions)
            plan = plan_structure(selection.variables, doc.codelists)
            message = resolve_structure(plan, dsd_id=wave.label, dataflow=True)
            for fmt in ("sdmx-ml-2.1", "sdmx-json-2.0"):
                validate_output(BACKENDS[fmt].render(message), fmt)


def test_json_keys_are_exactly_sdmx_json() -> None:
    """The JSON Schema allows unknown keys, so pin the SDMX-JSON names."""
    data = json.loads(_convert(DATA / "ddi33_instance.xml", None, "sdmx-json-2.0"))
    meta = data["meta"]
    assert meta["test"] is False
    assert meta["contentLanguages"] == ["en", "fr"]
    assert meta["prepared"].endswith("Z")
    content = data["data"]
    assert set(content) == {
        "codelists",
        "conceptSchemes",
        "dataStructures",
        "dataflows",
    }
    geo = next(cl for cl in content["codelists"] if cl["id"] == "CL_GEOGRAPHY")
    assert {"id": "12", "parent": "E"}.items() <= next(
        c for c in geo["codes"] if c["id"] == "12"
    ).items()
    prov = content["conceptSchemes"][0]["concepts"][0]
    assert prov["description"] == "In which province do you live?"
    assert prov["descriptions"]["fr"] == "Dans quelle province habitez-vous?"
    dsd = content["dataStructures"][0]
    assert dsd["annotations"] == [
        {
            "type": "StudyURN",
            "text": "urn:example:study",
            "texts": {"en": "urn:example:study"},
        }
    ]
    parts = dsd["dataStructureComponents"]
    dims = parts["dimensionList"]
    assert dims["id"] == "DimensionDescriptor"
    assert dims["dimensions"][0]["localRepresentation"]["enumeration"].endswith(
        "Codelist=ca.example:CL_GEOGRAPHY(1.0.0)"
    )
    assert dims["timeDimension"] == {
        "id": "TIME_PERIOD",
        "conceptIdentity": dims["timeDimension"]["conceptIdentity"],
        "localRepresentation": {"format": {"dataType": "ObservationalTimePeriod"}},
    }
    attrs = parts["attributeList"]
    assert attrs["id"] == "AttributeDescriptor"
    age = attrs["attributes"][0]
    assert age["usage"] == "optional"
    assert age["attributeRelationship"] == {"observation": {}}
    assert age["localRepresentation"] == {"format": {"dataType": "Decimal"}}
    measures = parts["measureList"]
    assert measures["id"] == "MeasureDescriptor"
    assert [m["id"] for m in measures["measures"]] == ["OBS_VALUE"]
    assert content["dataflows"][0]["structure"].endswith(
        "DataStructure=ca.example:DDI33_INSTANCE(1.0.0)"
    )
