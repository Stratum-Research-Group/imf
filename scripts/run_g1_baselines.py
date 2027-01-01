#!/usr/bin/env python3
"""
scripts/run_g1_baselines.py
Runs a multi-tactic G1 baseline matrix across starter schemas and prints
per-tactic close/reject counts so no schema can game G1 by picking one tactic.
"""

from __future__ import annotations

import os
import subprocess
import sys
import tempfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))

from imf.gym_schemas import (
    s01_linear_congruence as s01,
    s05_sum_odd as s05,
    s13_am_gm as s13,
    s17_quadratic_monotone as s17,
    s19_least_element as s19,
    s31_division_algorithm as s31,
)

TACTICS = ["omega", "simp", "decide"]


def try_tactic(stmt: str, tactic: str, timeout_s: int = 10) -> bool:
    code = f"theorem _g1_probe : {stmt} := by {tactic}\n"
    with tempfile.NamedTemporaryFile("w", suffix=".lean", delete=False, encoding="utf-8") as tf:
        tf.write(code)
        p = tf.name
    try:
        res = subprocess.run(["lean", "-j", "1", p], capture_output=True, text=True, timeout=timeout_s)
        return res.returncode == 0
    except subprocess.TimeoutExpired:
        return False
    finally:
        try:
            os.unlink(p)
        except OSError:
            pass


def main() -> int:
    schemas = [
        ("S01", s01),
        ("S05", s05),
        ("S13", s13),
        ("S17", s17),
        ("S19", s19),
        ("S31", s31),
    ]
    print(f"{'Schema':8s} " + " ".join(f"{t:>10s}" for t in TACTICS) + "   Verdict")
    print("-" * 60)
    for name, mod in schemas:
        # Collect 30 TRUE instances only so false instances never dilute the denominator
        true_recs = []
        idx = 1
        while len(true_recs) < 30 and idx <= 200:
            r = mod.instantiate(idx, 1)
            if r["polarity"] == "true":
                true_recs.append(r)
            idx += 1
        row = []
        any_high = False
        for tac in TACTICS:
            closed = sum(1 for r in true_recs if try_tactic(r["statement"], tac))
            row.append(f"{closed}/{len(true_recs)}")
            if true_recs and closed == len(true_recs):
                any_high = True
        verdict = "REJECT (auto-closed)" if any_high else "SURVIVES (core)"
        print(f"{name:8s} " + " ".join(f"{c:>10s}" for c in row) + f"   {verdict}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
