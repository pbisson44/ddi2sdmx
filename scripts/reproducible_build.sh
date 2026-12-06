#!/usr/bin/env bash
# Build the distributions twice from the same commit and check that the
# files are identical, byte for byte.
#
#   bash scripts/reproducible_build.sh          # ddi2sdmx wheel and sdist
#   bash scripts/reproducible_build.sh --core   # also the Rust reader's wheel
#
# File times inside the archives come from SOURCE_DATE_EPOCH, set to the
# time of the last commit, so anyone can rebuild a release and compare
# hashes with the published files.
set -euo pipefail
cd "$(dirname "$0")/.."

export SOURCE_DATE_EPOCH="${SOURCE_DATE_EPOCH:-$(git log -1 --format=%ct)}"
work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT

build() {
    local out="$1"
    uv build --quiet --out-dir "$out/python"
    if [[ "${CORE:-}" == 1 ]]; then
        # Paths of this machine must not end up in the binary.
        (cd rust/ddi2sdmx-core &&
            RUSTFLAGS="--remap-path-prefix=$PWD=. --remap-path-prefix=$HOME=~" \
            uvx --from maturin==1.9.6 maturin build --release --locked \
                --quiet --out "$out/core" >/dev/null)
        cargo clean --quiet --manifest-path rust/ddi2sdmx-core/Cargo.toml --release
    fi
}

[[ "${1:-}" == "--core" ]] && CORE=1
build "$work/a"
build "$work/b"

status=0
while IFS= read -r file; do
    rel="${file#"$work/a/"}"
    if cmp -s "$file" "$work/b/$rel"; then
        printf 'same     %s  %s\n' "$(sha256sum "$file" | cut -c1-16)" "$rel"
    else
        printf 'DIFFERS  %s\n' "$rel"
        status=1
    fi
done < <(find "$work/a" -type f \( -name "*.whl" -o -name "*.tar.gz" \) | sort)
exit "$status"
