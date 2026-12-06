#!/usr/bin/env bash
# The full local gate: the same checks CI runs, in the same order.
# Run from anywhere:  bash scripts/check.sh
# Pass extra pytest arguments after the script name, e.g. -m "not slow".
set -euo pipefail
cd "$(dirname "$0")/.."

step() { printf '\n== %s\n' "$*"; }

step "Install the locked environment"
uv sync --locked --all-extras

step "Dependencies (pip-audit: known vulnerabilities in the lock file)"
reqs="$(mktemp)"
trap 'rm -f "$reqs"' EXIT
# The Rust reader is built from this repository, not downloaded: audit the rest.
uv export --frozen --all-extras --no-emit-project \
    --no-emit-package ddi2sdmx-core --format requirements-txt -q > "$reqs"
uv run pip-audit --strict --disable-pip --progress-spinner off -r "$reqs"

step "Lint (ruff: style, naming, docstrings, complexity, security)"
uv run ruff check src/ tests/ scripts/ fuzz/ demo/ .github/scripts/

step "Format (ruff)"
uv run ruff format --check src/ tests/ scripts/ fuzz/ demo/ .github/scripts/

step "Types (mypy --strict: package, tests, scripts; Linux and Windows)"
uv run mypy
uv run mypy --platform win32

step "Markdown (pymarkdown)"
git ls-files -z '*.md' ':!docs/en/about/design.md' \
    ':!src/ddi2sdmx/schemas/ddi_*/**' |
    xargs -0 uv run pymarkdown --config .pymarkdown.json scan

step "Docs sites, English and French (zensical build --strict)"
bash scripts/build_docs.sh

step "Rust reader: format, lint, tests (cargo)"
(
    cd rust/ddi2sdmx-core
    cargo fmt --check
    cargo clippy --quiet --all-targets --features abi3 -- -D warnings
    cargo test --quiet
)

step "Tests (line and branch coverage must stay at or above 98%)"
uv run pytest tests/ --cov=ddi2sdmx --cov-report=term --cov-fail-under=98 "$@"

printf '\nAll checks passed.\n'
