#!/usr/bin/env bash
# Puts a folder online as the ONE commit of a data branch, and sends only what GitHub does not have yet.
#   push_branch.sh DIR BRANCH MESSAGE      env: URL (remote address with token)
# Before (until 1 Jan 2027) every update sent the whole branch again. Nothing is sent when nothing changed.
set -euo pipefail
cd "$1"; B=$2; M=$3; rm -rf .git; git init -q -b "$B"
git config user.name "github-actions[bot]"; git config user.email "41898282+github-actions[bot]@users.noreply.github.com"
git remote add origin "$URL"
# the list of files that are online (without their contents): lets git leave them out. If this fails, everything is sent, as before.
git fetch -q --depth 1 --filter=blob:none origin "+refs/heads/$B:refs/remotes/origin/$B" || echo "no list of the online files: sending everything"
git add -A
T=$(git write-tree)
if [ "$T" = "$(git rev-parse -q --verify "refs/remotes/origin/$B^{tree}" || true)" ]; then
  git rev-parse "refs/remotes/origin/$B" > .git/SHA; echo "$B: nothing changed, nothing sent"
else
  C=$(git commit-tree "$T" -m "$M"); git update-ref "refs/heads/$B" "$C"; echo "$C" > .git/SHA
  for i in 1 2 3; do git push -f --progress origin "$B" 2>&1 | tr '\r' '\n' | grep -E "^Total|Writing objects: 100|->|rror|rejected|fatal" && [ "${PIPESTATUS[0]}" = 0 ] && break; [ $i = 3 ] && exit 1; sleep "${PAUSE:-20}"; done
fi
[ -n "${GITHUB_OUTPUT:-}" ] && echo "sha=$(cat .git/SHA)" >> "$GITHUB_OUTPUT" || true
