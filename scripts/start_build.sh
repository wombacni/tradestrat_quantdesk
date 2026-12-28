#!/usr/bin/env bash
# Start the site's build (pages.yml), unless one is waiting already: builds run one at a time, a
# waiting one reads the newest state when its turn comes, and a second one would push it out of the
# queue (that could be the run after the close). Needs GH_TOKEN and GH_REPO.
set -eo pipefail
waiting="$(gh run list --workflow pages.yml --limit 10 --json status \
  --jq '[.[]|select(.status=="pending" or .status=="queued" or .status=="waiting" or .status=="requested")]|length')"
if [[ "$waiting" == "0" ]]; then
  gh workflow run pages.yml --ref main -f coins=true
else
  echo "a build is waiting already and takes this along"
fi
