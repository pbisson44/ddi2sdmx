#!/usr/bin/env bash
# Build the documentation: the English site into site/, the French one into
# site/fr/. Strict: a broken link or a missing page fails the build.
# Run from anywhere:  bash scripts/build_docs.sh
set -euo pipefail
cd "$(dirname "$0")/.."

uv run --no-sync python scripts/gen_cli_docs.py --check
uv run --no-sync python scripts/gen_answer_keys.py --check
uv run --no-sync python scripts/gen_figures.py --check
uv run --no-sync zensical build --strict --clean
uv run --no-sync zensical build --strict -f zensical.fr.toml
