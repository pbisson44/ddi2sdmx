"""The steps between reading and planning: waves, enrichment, quarters."""

from __future__ import annotations

import pytest

from ddi2sdmx.exceptions import Ddi2SdmxError
from ddi2sdmx.model import Concept, PhysicalInstance, QuestionItem, Variable
from ddi2sdmx.passes import enrich_variables, find_quarters, find_wave


def test_enrich_takes_concept_text_and_question() -> None:
    """A variable without its own label takes its concept's; descriptions
    and question text are copied; the count of linked questions is returned."""
    bare = Variable(id="v1", name="SEX", label="SEX", concept_ref="c1")
    named = Variable(
        id="v2", name="AGE", label="Age", concept_ref="c2", question_ref="q2"
    )
    concepts = {
        "c1": Concept(
            "c1",
            "Sex",
            "Sex of person",
            "Biological sex",
            {"en": "Sex of person"},
            {"en": "Biological sex"},
        ),
        "c2": Concept("c2", "Age", "Age concept", "", {}, {}),
    }
    questions = {
        "q2": QuestionItem("q2", "How old are you?", {"en": "How old are you?"})
    }
    linked = enrich_variables([bare, named], concepts, questions)
    assert linked == 1
    assert (bare.label, bare.labels) == ("Sex of person", {"en": "Sex of person"})
    assert bare.concept_description == "Biological sex"
    assert bare.concept_descriptions == {"en": "Biological sex"}
    assert named.label == "Age"  # its own label wins
    assert named.concept_description is None  # empty becomes None
    assert named.question_text == "How old are you?"
    assert named.question_texts == {"en": "How old are you?"}


def test_concept_name_when_it_has_no_label() -> None:
    """With no concept label, the concept name is used."""
    var = Variable(id="v", name="X", label="", concept_ref="c")
    enrich_variables([var], {"c": Concept("c", "Concept X", "", "")}, {})
    assert var.label == "Concept X"


def test_unknown_wave_lists_at_most_30() -> None:
    """The error lists the first 30 waves and says how many more."""
    waves = [PhysicalInstance(id=f"w{i}", label=f"Wave {i}") for i in range(32)]
    with pytest.raises(Ddi2SdmxError) as exc:
        find_wave(waves, "nope")
    message = exc.value.message
    assert "w29  Wave 29" in message
    assert "w30" not in message
    assert message.endswith("... and 2 more")
    assert "is not a wave in this file" in message


@pytest.mark.parametrize(
    ("count", "tail"), [(30, "w29  Wave 29"), (31, "... and 1 more")]
)
def test_wave_list_boundary(count: int, tail: str) -> None:
    """Exactly 30 waves are all listed; the 31st is counted, not shown."""
    waves = [PhysicalInstance(id=f"w{i}", label=f"Wave {i}") for i in range(count)]
    with pytest.raises(Ddi2SdmxError) as exc:
        find_wave(waves, "nope")
    lines = exc.value.message.split("\n")
    assert lines[0] == "'nope' is not a wave in this file. Use one of these IDs:"
    assert lines[1:3] == ["  w0  Wave 0", "  w1  Wave 1"]
    assert lines[-1] == f"  {tail}"
    assert len(lines) == 31 + (count > 30)


def test_label_shared_by_two_waves_is_refused() -> None:
    """A label two waves share does not pick one of them."""
    waves = [PhysicalInstance(id=f"w{i}", label="Wave") for i in range(2)]
    with pytest.raises(Ddi2SdmxError) as exc:
        find_wave(waves, "wave")
    assert exc.value.message.startswith("'wave' matches several waves. Use one of")


def test_quarters_both_ways() -> None:
    """'Q1 2023' and '2023 Q4' are both found, sorted, written YYYY-Qn."""
    found = find_quarters(
        [
            Variable(id="a", name="A", label="Q1 2023 sales"),
            Variable(id="b", name="B", label="sales 2022 q4"),
        ]
    )
    assert found == ["2022-Q4", "2023-Q1"]
