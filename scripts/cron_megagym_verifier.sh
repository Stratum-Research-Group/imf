#!/usr/bin/env bash
# scripts/cron_megagym_verifier.sh
# Automated Cronjob Runner for MegaGym Formal Verification Pipeline.
# Executes Mathlib proof integrity audit and verification pipeline periodically.

set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$REPO_ROOT"

LOG_DIR="$REPO_ROOT/logs/megagym_cron"
mkdir -p "$LOG_DIR"
TIMESTAMP="$(date -u +"%Y%m%d_%H%M%S")"
LOG_FILE="$LOG_DIR/verifier_${TIMESTAMP}.log"

echo "[$(date -u)] Starting automated MegaGym verification run..." | tee -a "$LOG_FILE"

# 1. Normalize and ingest any newly generated formal scaffolds into Mathlib standard
echo "[$(date -u)] Normalizing active Lean formal modules to Mathlib standard..." | tee -a "$LOG_FILE"
uv run python -c "import sys; sys.path.insert(0, '.'); from scripts.auto_upgrade_imf_mathlib import normalize_scaffolds; normalize_scaffolds()" >> "$LOG_FILE" 2>&1

# 2. Mathlib proof integrity check
echo "[$(date -u)] Auditing Mathlib proof integrity in lean/ and lean_pilot/Pilot/..." | tee -a "$LOG_FILE"
uv run python scripts/verify_mathlib_proof_integrity.py --all --strict >> "$LOG_FILE" 2>&1
uv run python scripts/verify_mathlib_proof_integrity.py --dir lean_pilot/Pilot >> "$LOG_FILE" 2>&1

# 2. Lean 4 Pilot Lake build & kernel check
echo "[$(date -u)] Checking Lean 4 Lake build in lean_pilot/..." | tee -a "$LOG_FILE"
(cd lean_pilot && lake build Pilot) >> "$LOG_FILE" 2>&1

# 3. Canonical MegaGym verification pipeline (fast regression suite)
echo "[$(date -u)] Running Canonical MegaGym Pipeline..." | tee -a "$LOG_FILE"
uv run python scripts/run_megagym_pipeline.py --skip-gpu --fast >> "$LOG_FILE" 2>&1

echo "[$(date -u)] Automated MegaGym verification run completed successfully." | tee -a "$LOG_FILE"
