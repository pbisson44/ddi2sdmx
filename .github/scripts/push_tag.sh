#!/usr/bin/env bash
# Tag the checked-out commit and push the tag, unless the tag exists already
# (a pushed tag, or a release run again). The release workflow runs it.
#
#   bash .github/scripts/push_tag.sh v0.0.1
set -euo pipefail
tag="$1"
if git rev-parse -q --verify "refs/tags/$tag" >/dev/null; then
    echo "$tag exists already."
    exit 0
fi
git config user.name "github-actions[bot]"
git config user.email "41898282+github-actions[bot]@users.noreply.github.com"
git tag -a "$tag" -m "Release $tag" "${GITHUB_SHA:-HEAD}"
git push origin "refs/tags/$tag"
echo "Pushed $tag."
