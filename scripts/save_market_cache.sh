#!/usr/bin/env bash
# Replace the orphan branch `market-cache` by the present state of history/market_cache.
# One commit, replaced every run: neither main nor the changelog gets 30 commits a day.
set -eo pipefail
cd history/market_cache
[[ -d .git ]] || { git init -q; git remote add origin "https://github.com/${GITHUB_REPOSITORY}.git"; }
# reuse the credentials actions/checkout stored for the main repository
hdr="$(git -C "$GITHUB_WORKSPACE" config --local --get http.https://github.com/.extraheader || true)"
[[ -z "$hdr" ]] || git config http.https://github.com/.extraheader "$hdr"
git config user.name "quantdesk-bot"
git config user.email "41898282+github-actions[bot]@users.noreply.github.com"
git checkout -q --orphan snapshot
git add -A
git commit -q -m "market cache $(date -u +%FT%TZ)" || exit 0
git push -q --force origin HEAD:refs/heads/market-cache \
  || echo "::warning::could not push the market cache; the next run starts from the old one"
