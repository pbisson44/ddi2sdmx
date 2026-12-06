"""The typed mapping file: rules that choose roles and reuse."""

from __future__ import annotations

import dataclasses
import warnings
from pathlib import Path

import pytest
from click.testing import CliRunner

from ddi2sdmx import convert
from ddi2sdmx.cli import main
from ddi2sdmx.exceptions import Ddi2SdmxError
from ddi2sdmx.frontends import read_document
from ddi2sdmx.mapping import compile_mapping, load_mapping

DATA = Path(__file__).parent / "data"
SURVEY = DATA / "ddi33_instance.xml"  # PROV and GENHLTH coded, AGE numeric

RULES = """
[[rule]]
when = { label = "province*" }
role = "dimension"
concept = "SDMX:CROSS_DOMAIN_CONCEPTS(1.0).FREQ"

[[rule]]
when = { coded = true, name = "G*" }
role = "dimension"

[[rule]]
when = { representation = "Numeric" }
role = "attribute"

[[rule]]
when = { name = "NOTHING" }
role = "attribute"
"""


def _write(tmp_path: Path, text: str, name: str = "map.toml") -> Path:
    path = tmp_path / name
    path.write_text(text, encoding="utf-8")
    return path


def _variables() -> list:  # type: ignore[type-arg]
    return read_document(SURVEY, None)[1].variables


def test_first_matching_rule_decides(tmp_path: Path) -> None:
    compiled = compile_mapping(load_mapping(_write(tmp_path, RULES)), _variables())
    assert compiled.dimensions == ["PROV", "GENHLTH"]
    assert compiled.decided == {"PROV": 1, "GENHLTH": 2, "AGE": 3}
    assert compiled.concepts == {"PROV": "SDMX:CROSS_DOMAIN_CONCEPTS(1.0).FREQ"}
    assert compiled.unused == [4]
    lines = compiled.explain(_variables())
    assert lines[0].split()[:4] == ["PROV", "dimension", "rule", "1"]
    assert "concept SDMX:CROSS_DOMAIN_CONCEPTS(1.0).FREQ" in lines[0]
    assert any(line.split()[:2] == ["AGE", "attribute"] for line in lines)


def test_convert_with_a_mapping(tmp_path: Path) -> None:
    with pytest.warns(UserWarning, match="match no variable: 4"):
        result = convert(SURVEY, mapping=_write(tmp_path, RULES), validate=True)
    assert result.stats.n_dimensions == 2
    assert result.stats.n_attributes == 1
    assert b"Concept=SDMX:CROSS_DOMAIN_CONCEPTS(1.0).FREQ" in result.sdmx_bytes
    # Explicit settings win over the mapping.
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        explicit = convert(
            SURVEY, mapping=_write(tmp_path, RULES), dimensions=["GENHLTH"]
        )
    assert explicit.stats.n_dimensions == 1


def test_a_mapping_without_dimensions_keeps_the_default(tmp_path: Path) -> None:
    rules = '[[rule]]\nwhen = { name = "AGE" }\nrole = "attribute"\n'
    compiled = compile_mapping(load_mapping(_write(tmp_path, rules)), _variables())
    assert compiled.dimensions is None
    assert compiled.explain(_variables())[0].split()[1] == "default"
    assert compiled.notes == [
        "Attribute rules (1) change nothing without a dimension rule, so the "
        "default applies (every coded variable is a dimension)."
    ]
    plain = convert(SURVEY)
    with pytest.warns(UserWarning, match="change nothing"):
        mapped = convert(SURVEY, mapping=_write(tmp_path, rules))
    assert mapped.stats.n_dimensions == plain.stats.n_dimensions


@pytest.mark.filterwarnings("ignore:Mapping rules that match no variable")
def test_dimension_rules_that_match_nothing_keep_the_default(
    tmp_path: Path,
) -> None:
    """mapping and convert agree: the default dimensions, and a note why."""
    rules = '[[rule]]\nwhen = { name = "NOPE" }\nrole = "dimension"\n'
    path = _write(tmp_path, rules)
    compiled = compile_mapping(load_mapping(path), _variables())
    assert compiled.dimensions is None
    assert compiled.notes[0].startswith("No dimension rule matches a variable")
    with pytest.warns(UserWarning, match="No dimension rule matches"):
        mapped = convert(SURVEY, mapping=path)
    assert mapped.stats.n_dimensions == convert(SURVEY).stats.n_dimensions
    result = CliRunner().invoke(main, ["mapping", str(path), "--physical", str(SURVEY)])
    assert result.exit_code == 0
    assert "default" in result.stdout
    assert "No dimension rule matches" in result.stderr


def test_representation_ignores_case(tmp_path: Path) -> None:
    lower = '[[rule]]\nwhen = { representation = "numeric" }\nrole = "attribute"\n'
    upper = lower.replace("numeric", "Numeric")
    assert load_mapping(_write(tmp_path, lower)) == load_mapping(
        _write(tmp_path, upper)
    )


def test_codelist_reuse_goes_to_the_planned_codelist(tmp_path: Path) -> None:
    rules = (
        '[[rule]]\nwhen = { name = "PROV" }\nrole = "dimension"\n'
        'codelist = "SDMX:CL_FREQ(1.0)"\n'
    )
    with pytest.raises(Ddi2SdmxError, match="lacks codes"):
        convert(SURVEY, mapping=_write(tmp_path, rules))


@pytest.mark.parametrize(
    ("text", "message"),
    [
        ('[[rule]]\nwhen = {}\nrole = "dimension"\n', "rule 1, when: when needs"),
        ('[[rule]]\nwhen = { name = "X" }\nrole = "measure"\n', "rule 1, role"),
        ('[[rule]]\nwhen = { name = "X" }\nrole = "dimension"\ncolour = 1\n', "colour"),
        ('[[rule]]\nwhen = { size = 3 }\nrole = "dimension"\n', "when.size"),
        (
            '[[rule]]\nwhen = { name = "X" }\nrole = "dimension"\nconcept = "FREQ"\n',
            "rule 1: 'FREQ' is not a reference",
        ),
        (
            '[[rule]]\nwhen = { name = "X" }\nrole = "attribute"\n'
            'codelist = "A:B(1).C"\n',
            "is not a reference like AGENCY:ID(VERSION)",
        ),
        ("rule = 3\n", "rule: Input should be a valid list"),
        ("[[rule]\n", "not valid TOML"),
    ],
)
def test_type_errors_name_the_rule(tmp_path: Path, text: str, message: str) -> None:
    with pytest.raises(Ddi2SdmxError) as err:
        load_mapping(_write(tmp_path, text))
    assert message in err.value.message


def test_missing_file() -> None:
    with pytest.raises(Ddi2SdmxError, match="not found"):
        load_mapping("no/such/map.toml")


def test_codelist_on_an_uncoded_variable(tmp_path: Path) -> None:
    rules = (
        '[[rule]]\nwhen = { name = "AGE" }\nrole = "attribute"\n'
        'codelist = "SDMX:CL_FREQ(1.0)"\n'
    )
    with pytest.raises(Ddi2SdmxError, match="AGE, which has no codelist"):
        compile_mapping(load_mapping(_write(tmp_path, rules)), _variables())


def test_cli(tmp_path: Path) -> None:
    runner = CliRunner()
    mapping = _write(tmp_path, RULES)
    shown = runner.invoke(main, ["mapping", str(mapping), "--physical", str(SURVEY)])
    assert shown.exit_code == 0
    assert "PROV" in shown.output
    assert "match no variable: 4" in shown.output
    bad = _write(tmp_path, '[[rule]]\nwhen = {}\nrole = "dimension"\n', "bad.toml")
    refused = runner.invoke(main, ["mapping", str(bad), "--physical", str(SURVEY)])
    assert refused.exit_code == 1
    out = tmp_path / "out.xml"
    converted = runner.invoke(
        main,
        [
            "convert",
            "--physical",
            str(SURVEY),
            "--mapping",
            str(mapping),
            "--output-sdmx",
            str(out),
        ],
    )
    assert converted.exit_code == 0, converted.output
    assert b"CROSS_DOMAIN_CONCEPTS" in out.read_bytes()


def test_coded_condition_filters_both_ways(tmp_path: Path) -> None:
    """``coded = false`` keeps uncoded variables only, and the reverse."""
    rules = _write(
        tmp_path,
        '[[rule]]\nwhen = { coded = false }\nrole = "attribute"\n\n'
        '[[rule]]\nwhen = { coded = true }\nrole = "dimension"\n',
    )
    compiled = compile_mapping(load_mapping(rules), _variables())
    assert compiled.decided == {"PROV": 2, "GENHLTH": 2, "AGE": 1}


def test_same_name_in_two_waves_keeps_the_first_decision(tmp_path: Path) -> None:
    """A name met again (another wave) does not change the rule chosen."""
    first = _variables()
    again = [dataclasses.replace(v, id=v.id + "_2") for v in first]
    rules = _write(tmp_path, '[[rule]]\nwhen = { coded = true }\nrole = "dimension"\n')
    compiled = compile_mapping(load_mapping(rules), [*first, *again])
    assert compiled.dimensions == ["PROV", "GENHLTH"]
