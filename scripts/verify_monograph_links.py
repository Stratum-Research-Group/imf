#!/usr/bin/env python3
"""Verify that all Lean 4 proof paths referenced in monograph Markdown files exist on disk."""
import re
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
THESIS_DIR = REPO_ROOT / "docs" / "thesis"
VOLUMES = sorted(THESIS_DIR.glob("The_Sacred_Sanctum-Foundations_of_Sovereign_Intelligence_v*.md"))

missing = []
checked = 0

for vol in VOLUMES:
    text = vol.read_text(encoding="utf-8", errors="ignore")
    # Match lean/<file>.lean or volume_*/proofs/<file>.lean
    for match in re.findall(r"(?:\.\./\.\./)?(lean/[A-Za-z0-9_/\.\-]+\.lean|volume_[0-9_a-z]+/proofs/[A-Za-z0-9_/\.\-]+\.lean)", text):
        checked += 1
        target = (REPO_ROOT / match) if match.startswith("lean/") else (THESIS_DIR / match)
        if not target.exists():
            missing.append((vol.name, match))

if missing:
    for v, m in missing:
        print(f"[FAIL] {v}: missing referenced file {m}")
    sys.exit(1)

print(f"[PASS] Monograph cross-reference check: {checked} Lean path(s) verified across {len(VOLUMES)} volumes.")
