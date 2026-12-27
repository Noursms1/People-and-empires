#!/bin/sh
# Injects the commit sha into the page at build time, from the repo itself, and fails
# the build when the sha it would print is not the pushed HEAD. The generated file is
# excluded from the dirty check, otherwise every build would be dirty by definition.
set -e
repo=$(cd "$(dirname "$0")/.." && pwd)
dest=/downloads/page-life
ssh_cmd="ssh -i /tmp/ssh/pe_deploy_key -o IdentitiesOnly=yes -o StrictHostKeyChecking=accept-new -o UserKnownHostsFile=/tmp/ssh/known_hosts"

sha=$(git -C "$repo" rev-parse HEAD 2>/dev/null || echo unknown)
pushed=$(GIT_SSH_COMMAND="$ssh_cmd" git -C "$repo" ls-remote origin main 2>/dev/null | cut -f1)

dirty=$(git -C "$repo" status --porcelain -- . ':!page/src/commit.ts')

if [ -z "$sha" ] || [ "$sha" = "unknown" ]; then
    clean=false; state=unknown
elif [ -n "$dirty" ]; then
    clean=false; state=dirty
elif [ "$sha" != "$pushed" ]; then
    clean=false; state=unpushed
else
    clean=true; state=clean
fi

mkdir -p "$dest/src"
cp "$repo/page/src/App.tsx" "$repo/page/src/data.ts" "$dest/src/"
printf "export const COMMIT = { sha: '%s', clean: %s, state: '%s' };\n" "$sha" "$clean" "$state" > "$dest/src/commit.ts"
echo "sha=$sha pushed=$pushed clean=$clean state=$state"

if [ "$clean" != "true" ]; then
    echo "REFUSING TO PUBLISH: the page would not carry the pushed HEAD ($state)" >&2
    exit 1
fi
