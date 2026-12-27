#!/bin/sh
# Injects the commit sha into the page at build time and copies the committed page
# source into the published project, so the page is built from exactly what is
# committed. If the tree is dirty or the sha is unknown, the page is marked
# NOT PUBLISHED instead of printing a sha.
set -e
repo=$(cd "$(dirname "$0")/.." && pwd)
dest=/downloads/page-life
sha=$(git -C "$repo" rev-parse HEAD 2>/dev/null || echo unknown)
if [ -z "$sha" ] || [ "$sha" = "unknown" ]; then
    clean=false; state=unknown
elif [ -n "$(git -C "$repo" status --porcelain)" ]; then
    clean=false; state=dirty
else
    clean=true; state=clean
fi
mkdir -p "$dest/src"
cp "$repo/page/src/App.tsx" "$repo/page/src/data.ts" "$dest/src/"
printf "export const COMMIT = { sha: '%s', clean: %s, state: '%s' };\n" "$sha" "$clean" "$state" > "$dest/src/commit.ts"
echo "sha=$sha clean=$clean state=$state"
