#!/usr/bin/env bash
# Runs every check before a commit: stops at the first error.
set -euo pipefail
cd "$(dirname "$0")/.."
python3 scripts/validate.py | tail -1
python3 scripts/build.py | tail -1
python3 scripts/digest.py > /dev/null
python3 -m pytest -q | tail -1
node --test tests/status.test.js > /tmp/node-test.log 2>&1 || { grep -A20 '^not ok' /tmp/node-test.log; exit 1; }
echo "node: $(grep -E '^# pass' /tmp/node-test.log)"
