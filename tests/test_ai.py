"""Claude's mapping proposals: request shape, constraints, local checks.

No network: a fake client stands in for ``anthropic.Anthropic``.
``test_live_claude`` calls the real API when ANTHROPIC_API_KEY is set.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest
from click.testing import CliRunner

from ddi2sdmx import convert
from ddi2sdmx.ai import MODEL, AiProposals, ask_claude, build_request
from ddi2sdmx.backends.structure import StructureMessage
from ddi2sdmx.cli import main
from ddi2sdmx.exceptions import Ddi2SdmxError
from ddi2sdmx.reuse import load_references
from tests.test_reuse import FREQ, FREQ_CONCEPT, LOCAL, survey  # noqa: F401

pytestmark = pytest.mark.filterwarnings("ignore::UserWarning")


class FakeClient:
    """Records the request; answers with ``answer`` (a dict or a string)."""

    def __init__(self, answer: Any, stop_reason: str = "end_turn") -> None:  # noqa: ANN401
        self.answer = answer
        self.stop_reason = stop_reason
        self.requests: list[dict[str, Any]] = []
        self.beta = SimpleNamespace(messages=SimpleNamespace(create=self.create))

    def create(self, **kwargs: Any) -> Any:  # noqa: ANN401
        self.requests.append(kwargs)
        text = self.answer if isinstance(self.answer, str) else json.dumps(self.answer)
        return SimpleNamespace(
            stop_reason=self.stop_reason,
            model=MODEL,
            content=[
                SimpleNamespace(type="thinking", thinking=""),
                SimpleNamespace(type="text", text=text),
            ],
        )


def _msg(path: Path) -> StructureMessage:
    msg = convert(path, time_dimension=True).structure
    assert msg is not None
    return msg


def test_request_is_constrained_and_cached(survey: Path) -> None:  # noqa: F811
    """Fixed cached system prompt; metadata in the user turn; every ID in
    the schema is an enum of real candidates; refusal fallback on."""
    request = build_request(_msg(survey), load_references())
    assert request["model"] == "claude-opus-5-5"
    assert request["system"][0]["cache_control"] == {"type": "ephemeral"}
    assert request["fallbacks"] == "default"
    assert "server-side-fallback-2026-07-01" in request["betas"]
    assert "thinking" not in request  # adaptive by default on this model
    schema = request["output_config"]["format"]["schema"]
    props = schema["properties"]
    assert schema["additionalProperties"] is False
    dims = props["dimensions"]["items"]["properties"]["component"]["enum"]
    assert set(dims) == {"FREQ", "SEX"}
    lists = props["codelists"]["items"]["properties"]
    assert set(lists["local"]["enum"]) == {LOCAL, "CL_SEX"}
    assert FREQ in lists["reference"]["enum"]
    concepts = props["concepts"]["items"]["properties"]
    assert FREQ_CONCEPT in concepts["reference"]["enum"]
    sent = request["messages"][0]["content"]
    assert '"Annual"' in sent
    assert "Survey metadata" in sent


def test_proposals_are_checked(survey: Path) -> None:  # noqa: F811
    """Good proposals pass; a codelist missing codes, unknown IDs and bad
    references are dropped with a reason; placeholders are ignored."""
    answer = {
        "dimensions": [
            {"component": "SEX", "reason": "classification"},
            {"component": "OBS_VALUE", "reason": "nope"},
            {"component": "-", "reason": ""},
        ],
        "codelists": [
            {"local": LOCAL, "reference": FREQ, "reason": "same codes"},
            {"local": "CL_SEX", "reference": "SDMX:CL_OBS_STATUS(1.0)", "reason": "x"},
            {"local": "CL_SEX", "reference": "SDMX:CL_NONE(1.0)", "reason": "x"},
            {"local": "CL_SEX", "reference": "garbage", "reason": "x"},
            {"local": "-", "reference": "-", "reason": ""},
        ],
        "concepts": [
            {"component": "FREQ", "reference": FREQ_CONCEPT, "reason": "same meaning"},
            {"component": "SEX", "reference": "SDMX:X(1.0).Y", "reason": "x"},
            {"component": "SEX", "reference": "bad", "reason": "x"},
            {"component": "-", "reference": "-", "reason": ""},
        ],
        "notes": " Only labels in English. ",
    }
    client = FakeClient(answer)
    found = ask_claude(_msg(survey), load_references(), client)
    assert found.dimensions() == ["SEX"]
    kinds = {(p.kind, p.local, p.reference) for p in found.proposals}
    assert ("codelist", LOCAL, FREQ) in kinds
    assert ("concept", "FREQ", FREQ_CONCEPT) in kinds
    assert len(found.proposals) == 3
    assert len(found.rejected) == 6
    assert any("lacks codes 1, 2" in r for r in found.rejected)
    assert found.notes == "Only labels in English."
    config = found.config()
    assert 'dimensions = ["SEX"]' in config
    assert f'reuse_codelists = {{ {LOCAL} = "{FREQ}" }}' in config
    assert "# FREQ: same meaning" in config
    assert AiProposals().config() == ""


@pytest.mark.parametrize(
    ("client", "message"),
    [
        (FakeClient({}, stop_reason="refusal"), "declined"),
        (FakeClient({}, stop_reason="max_tokens"), "cut off"),
        (FakeClient("not json"), "not JSON"),
        (FakeClient("[1]"), "wrong shape"),
    ],
)
def test_bad_answers(survey: Path, client: FakeClient, message: str) -> None:  # noqa: F811
    """Refusals, truncation and malformed answers become clear errors."""
    with pytest.raises(Ddi2SdmxError, match=message):
        ask_claude(_msg(survey), load_references(), client)


def test_api_errors_and_missing_package(
    survey: Path,  # noqa: F811
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A failing call is reported; without anthropic, the install line."""

    def fail(**_kwargs: Any) -> Any:  # noqa: ANN401
        raise RuntimeError("connection refused")

    broken = SimpleNamespace(
        beta=SimpleNamespace(messages=SimpleNamespace(create=fail))
    )
    with pytest.raises(Ddi2SdmxError, match="could not be reached: connection refused"):
        ask_claude(_msg(survey), load_references(), broken)

    import builtins

    real = builtins.__import__

    def no_anthropic(name: str, *args: Any, **kwargs: Any) -> Any:  # noqa: ANN401
        if name == "anthropic":
            raise ImportError(name)
        return real(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", no_anthropic)
    with pytest.raises(Ddi2SdmxError, match=r"pip install 'ddi2sdmx\[ai\]'"):
        ask_claude(_msg(survey), load_references())


def test_cli_suggest_ai(
    survey: Path,  # noqa: F811
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """--ai prints the checked proposals, what was dropped, and notes."""
    import anthropic

    answer = {
        "dimensions": [{"component": "SEX", "reason": "classification"}],
        "codelists": [],
        "concepts": [{"component": "SEX", "reference": "SDMX:X(1.0).Y", "reason": "?"}],
        "notes": "Few labels.",
    }
    monkeypatch.setattr(anthropic, "Anthropic", lambda: FakeClient(answer))
    cfg = tmp_path / "c.toml"
    cfg.write_text(f'physical = "{survey.as_posix()}"\n', encoding="utf-8")
    result = CliRunner().invoke(main, ["suggest", "--config", str(cfg), "--ai"])
    assert result.exit_code == 0, result.output
    assert f"# Proposals from {MODEL}" in result.stdout
    assert 'dimensions = ["SEX"]' in result.stdout
    assert "# dropped: concept SEX -> SDMX:X(1.0).Y: unknown" in result.stdout
    assert "# notes: Few labels." in result.stdout
    monkeypatch.setattr(anthropic, "Anthropic", lambda: FakeClient({}, "refusal"))
    result = CliRunner().invoke(main, ["suggest", "--config", str(cfg), "--ai"])
    assert result.exit_code == 1
    assert "declined" in result.stderr


@pytest.mark.slow
@pytest.mark.live
@pytest.mark.skipif(not os.environ.get("ANTHROPIC_API_KEY"), reason="no API key")
def test_live_claude(survey: Path) -> None:  # noqa: F811
    """The real API accepts the request; whatever it says passes the checks."""
    found = ask_claude(_msg(survey), load_references())
    for proposal in found.proposals:
        assert proposal.kind in {"dimension", "codelist", "concept"}
