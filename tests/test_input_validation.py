"""Input files against the official DDI schemas (bundled)."""

from __future__ import annotations

import re
import sys
from importlib.resources import files
from pathlib import Path

import pytest
from click.testing import CliRunner

from ddi2sdmx import convert
from ddi2sdmx.cli import main
from ddi2sdmx.exceptions import Ddi2SdmxError
from ddi2sdmx.input_validation import DDI_SCHEMAS, input_errors, validate_input
from ddi2sdmx.sandbox import available

DATA = Path(__file__).parent / "data"
VALID = [
    "ddi31_instance.xml",
    "ddi32_instance.xml",
    "ddi33_instance.xml",
    "series_two_waves.xml",
    "ddi_codebook25.xml",
]

pytestmark = pytest.mark.filterwarnings("ignore::UserWarning")


@pytest.mark.parametrize("name", VALID)
def test_fixtures_are_valid_ddi(name: str) -> None:
    """Every test file passes the official schema of its version."""
    assert input_errors(DATA / name) == []
    validate_input(DATA / name)


def test_schemas_and_licence_are_bundled() -> None:
    """Each schema entry point ships, with the DDI Alliance licence."""
    root = files("ddi2sdmx").joinpath("schemas")
    for entry in DDI_SCHEMAS.values():
        assert root.joinpath(*entry.split("/")).is_file()
    licence = root.joinpath("DDI-LICENSE.txt").read_text(encoding="utf-8")
    assert "Creative Commons Attribution 4.0" in licence


def _sdmx_agency(lfs_xml_path: Path, tmp_path: Path) -> Path:
    """Copy the LFS example with the SDMX agency ID IE_CSO in place of ie.cso.

    DDI-L 3.3 wants agency IDs in reverse-domain form, so every r:Agency of
    the copy breaks the schema.
    """
    broken = tmp_path / "LFS.xml"
    text = lfs_xml_path.read_text(encoding="utf-8")
    broken.write_text(text.replace("ie.cso", "IE_CSO"), encoding="utf-8")
    return broken


def test_bundled_examples_are_valid_ddi(lfs_xml_path: Path, irl_xml_path: Path) -> None:
    """The examples the course uses pass the official DDI-L 3.3 schema."""
    for path in (lfs_xml_path, irl_xml_path):
        assert input_errors(path) == []
        validate_input(path)
    convert(lfs_xml_path, questionnaire_path=irl_xml_path, validate_input=True)


def test_invalid_input(lfs_xml_path: Path, tmp_path: Path) -> None:
    """A file that breaks the schema still converts, but not with validate_input."""
    broken = _sdmx_agency(lfs_xml_path, tmp_path)
    errors = input_errors(broken)
    assert errors
    assert "The value 'IE_CSO' is not accepted by the pattern" in errors[0]
    assert len(input_errors(broken, limit=2)) == 2
    convert(broken)
    with pytest.raises(
        Ddi2SdmxError, match=r"LFS.xml is not valid DDI-L 3\.3"
    ) as caught:
        convert(broken, validate_input=True)
    assert "... and" in caught.value.message
    if not available():
        pytest.skip("the sandbox needs POSIX resource limits")
    with pytest.raises(Ddi2SdmxError, match=re.escape("not valid DDI-L 3.3")):
        convert(broken, validate_input=True, sandbox=True)


def test_every_problem_is_counted(lfs_xml_path: Path, tmp_path: Path) -> None:
    """The message shows five problems and counts all the others."""
    broken = _sdmx_agency(lfs_xml_path, tmp_path)
    errors = input_errors(broken)
    assert len(errors) > 20
    with pytest.raises(Ddi2SdmxError) as caught:
        validate_input(broken)
    assert caught.value.message.endswith(f"\n  ... and {len(errors) - 5} more")


@pytest.mark.parametrize("sandbox", [False, True])
def test_the_questionnaire_is_checked_too(tmp_path: Path, sandbox: bool) -> None:
    """With validate_input, a questionnaire that breaks its schema stops the
    conversion, as the input does."""
    if sandbox and sys.platform == "win32":
        pytest.skip("the sandbox needs POSIX resource limits")
    text = (DATA / "ddi33_instance.xml").read_text(encoding="utf-8")
    broken = tmp_path / "questions.xml"
    broken.write_text(
        text.replace("<s:StudyUnit>", "<ddi:Bogus/><s:StudyUnit>", 1), encoding="utf-8"
    )
    physical = DATA / "ddi33_instance.xml"
    convert(physical, questionnaire_path=broken, sandbox=sandbox)
    with pytest.raises(Ddi2SdmxError, match=r"questions\.xml is not valid DDI-L"):
        convert(
            physical, questionnaire_path=broken, sandbox=sandbox, validate_input=True
        )


def test_invalid_codebook(tmp_path: Path) -> None:
    """An element the Codebook schema does not allow is reported."""
    text = (DATA / "ddi_codebook25.xml").read_text(encoding="utf-8")
    broken = tmp_path / "cb.xml"
    broken.write_text(
        text.replace("</stdyDscr>", "<notAllowed/></stdyDscr>", 1), encoding="utf-8"
    )
    errors = input_errors(broken)
    assert len(errors) == 1
    assert "notAllowed" in errors[0]
    with pytest.raises(Ddi2SdmxError, match=r"not valid DDI-Codebook 2\.5"):
        validate_input(broken)


def test_not_xml(garbage_xml: Path) -> None:
    """A file that is not XML is named as such."""
    with pytest.raises(Ddi2SdmxError):
        input_errors(garbage_xml)


@pytest.mark.skipif(not available(), reason="the sandbox needs POSIX resource limits")
def test_valid_input_in_the_sandbox() -> None:
    """The sandbox runs the same check."""
    convert(DATA / "ddi33_instance.xml", validate_input=True, sandbox=True)


def test_cli_and_config(lfs_xml_path: Path, tmp_path: Path) -> None:
    """--validate-input and the config key validate_input."""
    runner = CliRunner()
    broken = _sdmx_agency(lfs_xml_path, tmp_path)
    result = runner.invoke(
        main, ["convert", "--physical", str(broken), "--validate-input"]
    )
    assert result.exit_code == 1
    assert "is not valid DDI-L 3.3" in result.stderr
    cfg = tmp_path / "c.toml"
    cfg.write_text(
        f'physical = "{(DATA / "ddi33_instance.xml").as_posix()}"\n'
        "validate_input = true\n",
        encoding="utf-8",
    )
    out = tmp_path / "o.xml"
    result = runner.invoke(
        main, ["convert", "--config", str(cfg), "--output-sdmx", str(out)]
    )
    assert result.exit_code == 0, result.output


def test_malformed_input_is_named(tmp_path: Path) -> None:
    """A DDI-L file cut short is reported as not XML, not as invalid DDI."""
    cut = tmp_path / "cut.xml"
    cut.write_bytes(
        b'<FragmentInstance xmlns="ddi:instance:3_3" xmlns:r="ddi:reusable:3_3">'
        b"<Fragment><r:ID>x"
    )
    with pytest.raises(Ddi2SdmxError, match="is it a valid XML file"):
        input_errors(cut)


def test_a_schema_that_cannot_check_the_file_is_an_error(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """libxml2 can fail inside schema validation; that is a clear error,
    not a traceback."""
    from lxml import etree

    from ddi2sdmx import input_validation

    class Broken:
        def validate(self, _doc: object) -> bool:
            raise etree.XMLSchemaValidateError(
                "Internal error in XML Schema validation"
            )

    monkeypatch.setattr(input_validation, "ddi_schema", lambda _path: Broken())
    path = files("ddi2sdmx.examples.series").joinpath("Survey_series.xml")
    with pytest.raises(
        Ddi2SdmxError, match=r"Could not check .* against the DDI schema"
    ):
        input_errors(Path(str(path)))
