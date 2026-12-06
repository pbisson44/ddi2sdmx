"""Print a Markdown summary of the last ``mutmut run``.

Usage: python mutation_report.py [--min SCORE] [--save FILE]
       python mutation_report.py --merge FILE... [--min SCORE]
       (from the project root, after mutmut run)

With ``--min``, exit with status 1 when the score is below SCORE (a
percentage): the mutation gate. ``--save`` also writes each mutant's result
to a JSON file; ``--merge`` reads such files (one per CI shard) instead of
asking mutmut, so the gate judges the whole package.

The mutation score is the share of mutants the tests caught (killed, timed
out, or crashed the test run). Mutants not run ("not checked", for example
another shard's) and mutants mutmut skipped are left out. The table lists every module,
lowest score first, so the weakest tests stand out. Some survivors are
"equivalent" mutants that change nothing observable; those cannot be killed
and are fine to leave.
"""

import argparse
import json
import shutil
import subprocess
import sys
from collections import Counter, defaultdict
from pathlib import Path

CAUGHT = ("killed", "timeout", "segfault")
NOT_JUDGED = ("skipped", "not checked")


def from_mutmut() -> dict[str, str]:
    """Each mutant's result, as ``mutmut results --all true`` prints it."""
    mutmut = shutil.which("mutmut")
    if mutmut is None:
        sys.exit("mutmut is not installed")
    out = subprocess.run(  # noqa: S603 - the installed mutmut, fixed arguments
        [mutmut, "results", "--all", "true"],
        capture_output=True,
        text=True,
        check=False,
    ).stdout
    status: dict[str, str] = {}
    for line in out.splitlines():
        name, sep, state = line.strip().rpartition(": ")
        if sep:
            status[name] = state
    return status


def from_files(paths: list[Path]) -> dict[str, str]:
    """Each mutant's result, merged from ``--save`` files."""
    status: dict[str, str] = {}
    for path in paths:
        for name, state in json.loads(path.read_text(encoding="utf-8")).items():
            if state not in NOT_JUDGED or name not in status:
                status[name] = state
    return status


def module_of(name: str) -> str:
    """``ddi2sdmx.a.b.x_f__mutmut_1`` → ``ddi2sdmx.a.b``."""
    return name.split(".x_")[0].split(".xǁ")[0]


def score(counts: Counter[str]) -> tuple[int, int, float]:
    """Caught, judged, and the score in percent."""
    caught = sum(counts[s] for s in CAUGHT)
    judged = sum(n for s, n in counts.items() if s not in NOT_JUDGED)
    return caught, judged, 100 * caught / judged if judged else 0.0


def main() -> int:
    """Print the report; save, merge and gate as asked."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--min", type=float, default=None, metavar="SCORE")
    parser.add_argument("--save", type=Path, metavar="FILE")
    parser.add_argument("--merge", type=Path, nargs="+", metavar="FILE")
    args = parser.parse_args()

    status = from_files(args.merge) if args.merge else from_mutmut()
    if args.save:
        judged = {n: s for n, s in sorted(status.items()) if s not in NOT_JUDGED}
        args.save.write_text(json.dumps(judged, indent=0) + "\n", encoding="utf-8")

    counts = Counter(status.values())
    caught, judged, total = score(counts)
    print("## Mutation testing\n")
    print(f"**Score: {total:.1f}%** ({caught} of {judged} mutants caught)\n")
    print("| Result | Mutants |\n| --- | --- |")
    for state, n in counts.most_common():
        print(f"| {state} | {n} |")

    by_module: defaultdict[str, Counter[str]] = defaultdict(Counter)
    for name, state in status.items():
        by_module[module_of(name)][state] += 1
    rows = [(m, *score(c), c["survived"]) for m, c in by_module.items()]
    rows = [r for r in rows if r[2]]
    if rows:
        print("\n### By module\n")
        print("| Module | Score | Caught | Mutants | Survived |")
        print("| --- | --- | --- | --- | --- |")
        for module, got, of, pct, survived in sorted(rows, key=lambda r: r[3]):
            print(f"| `{module}` | {pct:.1f}% | {got} | {of} | {survived} |")
        print("\nInspect a survivor with `mutmut show <name>`.")

    if args.min is not None:
        verdict = "passes" if total >= args.min else "FAILS"
        print(f"\n**Gate:** {total:.1f}% {verdict} the minimum of {args.min:.1f}%.")
        if total < args.min:
            return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
