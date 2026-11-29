#!/usr/bin/env bash
# One-shot epoch driver. Usage: scripts/run_epoch.sh START END "Domain" [--push]
# Stops at first failure. Writes STATUS.md. Never rewrites Lean files.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."
S=$1; E=$2; D=$3; PUSH=${4:-}
fail(){ printf '# STATUS\nFAILED at: %s\n%s\n' "$1" "$(date -u)" > STATUS.md; echo "FAILED: $1"; exit 1; }
.venv/bin/python scripts/scale_megagym.py --start "$S" --end "$E" --domain "$D" || fail scale
.venv/bin/python scripts/verify_parquet_manifest_digests.py | tail -3 || fail digests
for f in $(git ls-files -m -o --exclude-standard 'lean/*.lean'); do lean "$f" || fail "lean:$f"; done
.venv/bin/python scripts/update_ledger.py "$E" "$D" || fail ledger
git add -f dist/IMF_32B_GRAND_CORPUS_MANIFEST.json "dist/parquet_lake/blocks_${S}_${E}.parquet"
git add docs lean scripts benchmarks papers
git commit -qm "feat(scaling): MegaGym to $((E*1000000)) steps — $D" || fail commit
[ "$PUSH" = "--push" ] && { git push -q origin main && git push -q github main || fail push; }
printf '# STATUS\nOK: blocks %s-%s (%s) commit %s\n%s\n' "$S" "$E" "$D" "$(git rev-parse --short HEAD)" "$(date -u)" > STATUS.md
cat STATUS.md
