"""Reusing existing codelists and concepts (the SDMX COG set, a registry)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest
from click.testing import CliRunner
from lxml import etree

from ddi2sdmx import ConversionResult, convert
from ddi2sdmx.backends import validate_output
from ddi2sdmx.backends.structure import Ref
from ddi2sdmx.cli import main
from ddi2sdmx.exceptions import Ddi2SdmxError
from ddi2sdmx.reuse import apply_reuse, load_references, parse_ref, suggest
from ddi2sdmx.rules import check_rules
from tests.helpers import structure_of
from tests.strategies import (
    CodeListSpec,
    CodeSpec,
    Survey,
    Texts,
    VariableSpec,
    fragments,
    write_fragment_instance,
)

pytestmark = pytest.mark.filterwarnings("ignore::UserWarning")

FREQ = "SDMX:CL_FREQ(1.0)"
FREQ_CONCEPT = "SDMX:CROSS_DOMAIN_CONCEPTS(1.0).FREQ"
#: The local codelist ID ddi2sdmx makes from the label "Frequency".
LOCAL = "CL_FREQUENCY"


@pytest.fixture
def survey(tmp_path: Path) -> Path:
    """A survey with a frequency variable (codes A, Q, M) and a sex one."""
    freq = CodeListSpec(
        "cl-freq",
        Texts("Frequency", None),
        (
            CodeSpec("A", Texts("Annual", "Annuel")),
            CodeSpec("Q", Texts("Quarterly", "Trimestriel")),
            CodeSpec("M", Texts("Monthly", "Mensuel")),
        ),
    )
    sex = CodeListSpec(
        "cl-sex",
        Texts("Sex", "Sexe"),
        (CodeSpec("1", Texts("Male", None)), CodeSpec("2", Texts("Female", None))),
    )
    variables = (
        VariableSpec("v-freq", "FREQ", Texts("Frequency", None), 0, "Code"),
        VariableSpec("v-sex", "SEX", Texts("Sex", None), 1, "Code"),
    )
    path = tmp_path / "survey.xml"
    path.write_bytes(write_fragment_instance(fragments(Survey((freq, sex), variables))))
    return path


def _msg(path: Path, **kwargs: Any) -> ConversionResult:  # noqa: ANN401
    return convert(
        path, lang=["en", "fr"], dataflow=True, time_dimension=True, **kwargs
    )


def test_parse_ref() -> None:
    """References with and without an item; anything else is refused."""
    assert parse_ref(FREQ, item=False) == Ref("SDMX", "CL_FREQ", "1.0")
    assert parse_ref(FREQ_CONCEPT, item=True).item == "FREQ"
    for bad, item in ((FREQ, True), (FREQ_CONCEPT, False), ("CL_FREQ", False)):
        with pytest.raises(Ddi2SdmxError, match="is not a reference like"):
            parse_ref(bad, item=item)


def test_bundled_cog_set() -> None:
    """The SDMX COG common set ships: five codelists and the concepts."""
    refs = load_references()
    kinds = sorted(str(a) for a in refs.artefacts.values())
    assert "Codelist SDMX:CL_FREQ(1.0)" in kinds
    assert "ConceptScheme SDMX:CROSS_DOMAIN_CONCEPTS(1.0)" in kinds
    assert len(kinds) == 6
    assert load_references(cog=False).artefacts == {}
    with pytest.raises(Ddi2SdmxError, match="File not found"):
        load_references(["nope.xml"])


def test_suggestions(survey: Path) -> None:
    """CL_FREQ is proposed with its evidence; so are the FREQ and
    TIME_PERIOD/OBS_VALUE concepts (same IDs). Sex codes 1/2 match nothing."""
    msg = structure_of(convert(survey, time_dimension=True))
    found = {(s.kind, s.local): s for s in suggest(msg, load_references())}
    freq = found[("codelist", LOCAL)]
    assert str(freq.ref) == FREQ
    assert freq.why == "all 3 codes are in it (of 8); 3 of 3 names agree"
    assert freq.config_line() == f'{LOCAL} = "{FREQ}"'
    assert str(found[("concept", "FREQ")].ref) == FREQ_CONCEPT
    assert ("concept", "OBS_VALUE") in found
    assert ("codelist", "CL_SEX") not in found


def test_reuse_writes_references_not_copies(survey: Path) -> None:
    """The reused codelist and concept leave the message; every format
    refers to them and still validates; the rules accept it."""
    plain = _msg(survey)
    reused = _msg(
        survey,
        reuse_codelists={LOCAL: FREQ},
        reuse_concepts={"FREQ": FREQ_CONCEPT},
        validate=True,
    )
    msg = structure_of(reused)
    assert LOCAL not in {cl.id for cl in msg.codelists}
    assert reused.stats.n_codelists == plain.stats.n_codelists - 1
    assert "FREQ" not in {c.id for c in msg.concepts}
    assert msg.codelist_urn(LOCAL).endswith("Codelist=SDMX:CL_FREQ(1.0)")
    assert msg.message_id != structure_of(plain).message_id
    assert check_rules(msg) == []
    assert b"Codelist=SDMX:CL_FREQ(1.0)" in reused.sdmx_bytes
    assert b"Concept=SDMX:CROSS_DOMAIN_CONCEPTS(1.0).FREQ" in reused.sdmx_bytes
    for fmt in ("sdmx-ml-2.1", "sdmx-json-2.0"):
        out = _msg(
            survey,
            reuse_codelists={LOCAL: FREQ},
            reuse_concepts={"FREQ": FREQ_CONCEPT},
            output_format=fmt,
            validate=True,
        ).sdmx_bytes
        if fmt == "sdmx-json-2.0":
            assert "Codelist=SDMX:CL_FREQ(1.0)" in json.dumps(json.loads(out))
        else:
            refs = etree.fromstring(out).iter("Ref")
            assert any(
                r.get("agencyID") == "SDMX" and r.get("id") == "CL_FREQ" for r in refs
            )
    # Without saying they are external, the references do not resolve.
    with pytest.raises(Ddi2SdmxError, match="unresolved codelist reference"):
        validate_output(reused.sdmx_bytes)


def test_provenance_names_what_is_reused(survey: Path, tmp_path: Path) -> None:
    """The provenance names a reused codelist, its codes and a reused concept
    by their own URNs, as the message refers to them, not by local ones that
    the message does not hold."""
    prov = tmp_path / "prov.ttl"
    _msg(
        survey,
        reuse_codelists={LOCAL: FREQ},
        reuse_concepts={"FREQ": FREQ_CONCEPT},
        output_prov=prov,
    )
    text = prov.read_text(encoding="utf-8")
    assert "<urn:sdmx:org.sdmx.infomodel.codelist.Codelist=SDMX:CL_FREQ(1.0)>" in text
    assert "<urn:sdmx:org.sdmx.infomodel.codelist.Code=SDMX:CL_FREQ(1.0)." in text
    assert f"Concept={FREQ_CONCEPT}>" in text
    assert f":{LOCAL}(" not in text
    assert ".FREQ> a prov:Entity" in text


@pytest.mark.parametrize("fmt", ["sdmx-ml-3.0", "sdmx-ml-2.1", "sdmx-json-2.0"])
def test_reusing_every_concept_writes_no_concept_scheme(survey: Path, fmt: str) -> None:
    """With every concept reused, no empty ConceptScheme is written."""
    out = convert(
        survey,
        dimensions=["FREQ", "SEX"],
        reuse_concepts={
            "FREQ": FREQ_CONCEPT,
            "SEX": "SDMX:CROSS_DOMAIN_CONCEPTS(1.0).CONF",  # any concept will do
            "OBS_VALUE": "SDMX:CROSS_DOMAIN_CONCEPTS(1.0).OBS_VALUE",
        },
        output_format=fmt,
        validate=True,
    ).sdmx_bytes
    assert b"ConceptScheme" not in out.replace(b"ConceptScheme=", b"")
    assert b"conceptSchemes" not in out


def test_reuse_errors(survey: Path) -> None:
    """Unknown local IDs, unknown targets and missing codes are named."""
    msg = structure_of(convert(survey))
    refs = load_references()
    assert apply_reuse(msg, refs) is msg
    cases = [
        ({"CL_NOPE": FREQ}, {}, "no codelist CL_NOPE"),
        ({LOCAL: "SDMX:CL_NOPE(1.0)"}, {}, r"not in the references\. .*--reuse-from"),
        ({LOCAL: "SDMX:CL_FREQ(9.9)"}, {}, r"CL_FREQUENCY: .* have version 1\.0 only"),
        ({"CL_SEX": "SDMX:CL_OBS_STATUS(1.0)"}, {}, "lacks codes 1, 2"),
        ({}, {"NOPE": FREQ_CONCEPT}, "no component NOPE"),
        ({}, {"FREQ": "SDMX:CROSS_DOMAIN_CONCEPTS(1.0).NOPE"}, "not in the refer"),
        (
            {},
            {"FREQ": "SDMX:CROSS_DOMAIN_CONCEPTS(2.0).FREQ"},
            r"have SDMX:CROSS_DOMAIN_CONCEPTS version 1\.0 only",
        ),
    ]
    for codelists, concepts, message in cases:
        with pytest.raises(Ddi2SdmxError, match=message):
            apply_reuse(msg, refs, codelists, concepts)


def test_reuse_from_a_file(survey: Path, tmp_path: Path) -> None:
    """A registry export adds references: here, our own CL_SEX, reused."""
    own = convert(survey, agency_id="CA_X").sdmx_bytes
    export = tmp_path / "registry.xml"
    export.write_bytes(own)
    result = convert(
        survey,
        reuse_codelists={"CL_SEX": "CA_X:CL_SEX(1.0.0)"},
        reuse_from=[export],
        validate=True,
    )
    assert b"Codelist=CA_X:CL_SEX(1.0.0)" in result.sdmx_bytes


def test_cli_suggest_and_reuse(survey: Path, tmp_path: Path) -> None:
    """'suggest' prints proposals and the lines to paste; the config and
    --reuse options apply them."""
    cfg = tmp_path / "c.toml"
    cfg.write_text(
        f'physical = "{survey.as_posix()}"\ntime_dimension = true\n', encoding="utf-8"
    )
    runner = CliRunner()
    result = runner.invoke(main, ["suggest", "--config", str(cfg)])
    assert result.exit_code == 0, result.output
    assert f"{LOCAL} -> {FREQ}" in result.stdout
    assert f'reuse_codelists = {{ {LOCAL} = "{FREQ}" }}' in result.stdout
    assert result.stdout.count("# Paste into the config") == 1
    cfg.write_text(
        cfg.read_text(encoding="utf-8")
        + f'reuse_codelists = {{ {LOCAL} = "{FREQ}" }}\n'
        + f'reuse_concepts = {{ FREQ = "{FREQ_CONCEPT}" }}\n',
        encoding="utf-8",
    )
    again = runner.invoke(main, ["suggest", "--config", str(cfg)]).stdout
    assert "FREQ ->" not in again  # already reused: not proposed again
    assert "OBS_VALUE ->" in again
    out = tmp_path / "o.xml"
    result = runner.invoke(
        main, ["convert", "--config", str(cfg), "--output-sdmx", str(out), "--validate"]
    )
    assert result.exit_code == 0, result.output
    assert b"Codelist=SDMX:CL_FREQ(1.0)" in out.read_bytes()
    result = runner.invoke(
        main,
        [
            "convert",
            "--physical",
            str(survey),
            "--reuse",
            f"{LOCAL}={FREQ}",
            "--reuse-concept",
            f"FREQ={FREQ_CONCEPT}",
            "--output-sdmx",
            str(out),
        ],
    )
    assert result.exit_code == 0, result.output
    result = runner.invoke(main, ["convert", "--physical", str(survey), "--reuse", "x"])
    assert result.exit_code == 2
    assert "write LOCAL=REF" in result.output
    bare = tmp_path / "bare.toml"
    bare.write_text(
        f'physical = "{survey.as_posix()}"\nreuse_codelists = {{ CL_FREQ = 1 }}\n',
        encoding="utf-8",
    )
    result = runner.invoke(main, ["convert", "--config", str(bare)])
    assert result.exit_code == 1
    assert "must be a table of strings" in result.stderr


def test_cli_suggest_nothing_and_errors(tmp_path: Path) -> None:
    """No match is said plainly; a broken config exits with 1."""
    cfg = tmp_path / "c.toml"
    data = Path(__file__).parent / "data" / "ddi33_instance.xml"
    cfg.write_text(f'physical = "{data.as_posix()}"\n', encoding="utf-8")
    result = CliRunner().invoke(main, ["suggest", "--config", str(cfg)])
    assert result.exit_code == 0
    cfg.write_text(
        f'physical = "{data.as_posix()}"\nreuse_from = ["nope.xml"]\n', encoding="utf-8"
    )
    result = CliRunner().invoke(main, ["suggest", "--config", str(cfg)])
    assert result.exit_code == 1
    assert "File not found" in result.stderr
