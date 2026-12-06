"""Print the project's quality metrics as Markdown (or JSON).

    uv run python scripts/quality_report.py            # after scripts/check.sh
    uv run python scripts/quality_report.py --json metrics.json

It reads what the gate leaves behind (``.coverage``, and ``mutants/`` after
``mutmut run``) and measures the rest itself:

- tests by kind: unit, property (Hypothesis), behaviour (Gherkin scenarios),
  live (opt-in), and the test files;
- line and branch coverage;
- mutation score, when a mutation run is present;
- McCabe complexity: the highest, the mean, and functions above 8;
- docstrings on the public API (every name in a public ``__all__``);
- lint findings (ruff) and lines of code.

CI prints it in the summary of the test job. The numbers it reports are
explained on the "Quality assurance" page of the documentation.

---

Affiche les mesures de qualité du projet en Markdown (ou en JSON).
"""

from __future__ import annotations

import argparse
import ast
import json
import re
import shutil
import subprocess
import sys
from collections import Counter
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src" / "ddi2sdmx"
TESTS = ROOT / "tests"
FEATURES = TESTS / "features"
_COMPLEX = 8


@dataclass
class Metrics:
    """Every number the report shows; ``None`` when it could not be measured."""

    tests: dict[str, int] = field(default_factory=dict)
    line_coverage: float | None = None
    branch_coverage: float | None = None
    total_coverage: float | None = None
    mutation_score: float | None = None
    mutants: dict[str, int] = field(default_factory=dict)
    complexity_max: int | None = None
    complexity_mean: float | None = None
    complex_functions: int | None = None
    public_names: int = 0
    public_documented: int = 0
    lint_findings: int | None = None
    lines_src: int = 0
    lines_tests: int = 0


def _python_files(folder: Path) -> list[Path]:
    return [p for p in sorted(folder.rglob("*.py")) if "__pycache__" not in p.parts]


def _decorated(node: ast.FunctionDef, name: str) -> bool:
    return any(name in ast.unparse(d) for d in node.decorator_list)


def count_tests() -> dict[str, int]:
    """Test functions by kind, and Gherkin scenarios (outline rows counted)."""
    kinds: Counter[str] = Counter()
    for path in TESTS.glob("test_*.py"):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        live_module = "mark.live" in path.read_text(encoding="utf-8").split("def ")[0]
        kinds["files"] += 1
        for node in ast.walk(tree):
            if isinstance(node, ast.FunctionDef) and node.name.startswith("test_"):
                if live_module or _decorated(node, "mark.live"):
                    kinds["live"] += 1
                elif _decorated(node, "given"):
                    kinds["property"] += 1
                else:
                    kinds["unit"] += 1
    kinds["scenarios"] = sum(_scenarios(p) for p in FEATURES.glob("*.feature"))
    kinds["features"] = len(list(FEATURES.glob("*.feature")))
    return dict(kinds)


def _scenarios(feature: Path) -> int:
    """Scenarios in a feature file, an outline counting once per example row."""
    count = 0
    lines = [line.strip() for line in feature.read_text(encoding="utf-8").splitlines()]
    in_examples = False
    header_seen = False
    for line in lines:
        if line.startswith("Scenario Outline:"):
            in_examples = False
        elif line.startswith("Scenario:"):
            count += 1
            in_examples = False
        elif line.startswith("Examples:"):
            in_examples, header_seen = True, False
        elif in_examples and line.startswith("|"):
            if header_seen:
                count += 1
            header_seen = True
        elif in_examples and line:
            in_examples = False
    return count


def coverage_numbers(metrics: Metrics) -> None:
    """Line, branch and combined coverage from ``.coverage``, if present."""
    if not (ROOT / ".coverage").exists():
        return
    out = ROOT / ".coverage-report.json"
    done = subprocess.run(  # noqa: S603 - our own interpreter, fixed arguments
        [sys.executable, "-m", "coverage", "json", "-q", "-o", str(out)],
        cwd=ROOT,
        capture_output=True,
        check=False,
    )
    if done.returncode != 0 or not out.exists():
        return
    totals = json.loads(out.read_text(encoding="utf-8"))["totals"]
    out.unlink()
    lines, branches = totals["num_statements"], totals.get("num_branches", 0)
    metrics.line_coverage = round(100 * totals["covered_lines"] / lines, 2)
    if branches:
        metrics.branch_coverage = round(100 * totals["covered_branches"] / branches, 2)
    metrics.total_coverage = round(totals["percent_covered"], 2)


def mutation_numbers(metrics: Metrics) -> None:
    """The mutation score from the last ``mutmut run``, if any."""
    mutmut = shutil.which("mutmut")
    if mutmut is None or not (ROOT / "mutants").exists():
        return
    out = subprocess.run(  # noqa: S603 - the installed mutmut, fixed arguments
        [mutmut, "results", "--all", "true"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    ).stdout
    states = Counter(
        line.rpartition(": ")[2] for line in out.splitlines() if ": " in line
    )
    judged = sum(n for s, n in states.items() if s not in ("skipped", "not checked"))
    if judged:
        caught = states["killed"] + states["timeout"]
        metrics.mutation_score = round(100 * caught / judged, 1)
        metrics.mutants = dict(states)


def complexity_numbers(metrics: Metrics) -> None:
    """McCabe complexity of every function in ``src``, as ruff measures it."""
    ruff = shutil.which("ruff")
    if ruff is None:
        return
    done = subprocess.run(  # noqa: S603 - the installed ruff, fixed arguments
        [
            ruff,
            "check",
            str(SRC),
            "--select",
            "C901",
            "--config",
            "lint.mccabe.max-complexity=0",
            "--output-format",
            "json",
            "--exit-zero",
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    scores = [
        int(m.group(1))
        for item in json.loads(done.stdout or "[]")
        if (m := re.search(r"too complex \((\d+) > 0\)", item["message"]))
    ]
    if scores:
        metrics.complexity_max = max(scores)
        metrics.complexity_mean = round(sum(scores) / len(scores), 2)
        metrics.complex_functions = sum(1 for s in scores if s > _COMPLEX)


def _public_all(tree: ast.Module) -> list[str]:
    for node in tree.body:
        if isinstance(node, ast.Assign | ast.AnnAssign):
            target = node.targets[0] if isinstance(node, ast.Assign) else node.target
            if isinstance(target, ast.Name) and target.id == "__all__":
                value = node.value
                if isinstance(value, ast.List | ast.Tuple):
                    return [ast.literal_eval(e) for e in value.elts]
    return []


def docstring_numbers(metrics: Metrics) -> None:
    """How many public functions and classes have a docstring."""
    for path in _python_files(SRC):
        if any(part.startswith("_") for part in path.relative_to(SRC).parts[:-1]):
            continue
        tree = ast.parse(path.read_text(encoding="utf-8"))
        public = set(_public_all(tree))
        for node in tree.body:
            defs = ast.FunctionDef | ast.AsyncFunctionDef | ast.ClassDef
            if isinstance(node, defs) and node.name in public:
                metrics.public_names += 1
                metrics.public_documented += ast.get_docstring(node) is not None


def lint_numbers(metrics: Metrics) -> None:
    """Findings ruff reports with the project's rules (the gate wants 0)."""
    ruff = shutil.which("ruff")
    if ruff is None:
        return
    done = subprocess.run(  # noqa: S603 - the installed ruff, fixed arguments
        [ruff, "check", "src", "tests", "scripts", "--output-format", "json", "-q"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    metrics.lint_findings = len(json.loads(done.stdout or "[]"))


def _lines(folder: Path) -> int:
    return sum(
        sum(1 for line in p.read_text(encoding="utf-8").splitlines() if line.strip())
        for p in _python_files(folder)
    )


def measure() -> Metrics:
    """Every metric this script knows."""
    metrics = Metrics(tests=count_tests())
    coverage_numbers(metrics)
    mutation_numbers(metrics)
    complexity_numbers(metrics)
    docstring_numbers(metrics)
    lint_numbers(metrics)
    metrics.lines_src = _lines(SRC)
    metrics.lines_tests = _lines(TESTS)
    return metrics


def _value(number: float | None, unit: str = "") -> str:
    return "not measured" if number is None else f"{number}{unit}"


def markdown(m: Metrics) -> str:
    """The report as a Markdown table."""
    t = m.tests
    documented = (
        f"{m.public_documented} of {m.public_names}"
        f" ({100 * m.public_documented / m.public_names:.0f}%)"
        if m.public_names
        else "not measured"
    )
    rows: list[tuple[str, str]] = [
        ("Tests: unit", str(t.get("unit", 0))),
        ("Tests: property (Hypothesis)", str(t.get("property", 0))),
        (
            "Tests: behaviour (Gherkin)",
            f"{t.get('scenarios', 0)} scenarios in {t.get('features', 0)} features",
        ),
        ("Tests: live (opt-in)", str(t.get("live", 0))),
        ("Test files", str(t.get("files", 0))),
        ("Coverage: lines", _value(m.line_coverage, "%")),
        ("Coverage: branches", _value(m.branch_coverage, "%")),
        ("Coverage: lines and branches (gate: 98%)", _value(m.total_coverage, "%")),
        ("Mutation score", _value(m.mutation_score, "%")),
        ("Complexity: highest (gate: 10)", _value(m.complexity_max)),
        ("Complexity: mean", _value(m.complexity_mean)),
        (f"Functions above complexity {_COMPLEX}", _value(m.complex_functions)),
        ("Public API with a docstring", documented),
        ("Lint findings (gate: 0)", _value(m.lint_findings)),
        ("Lines of code: package / tests", f"{m.lines_src} / {m.lines_tests}"),
    ]
    body = "\n".join(f"| {name} | {value} |" for name, value in rows)
    return f"## Quality metrics\n\n| Metric | Value |\n| --- | --- |\n{body}\n"


def main(argv: list[str] | None = None) -> int:
    """Measure, then print Markdown; ``--json FILE`` also writes JSON."""
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--json", type=Path, help="also write the numbers here")
    args = parser.parse_args(argv)
    metrics = measure()
    if args.json:
        data: dict[str, Any] = asdict(metrics)
        args.json.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    print(markdown(metrics))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
