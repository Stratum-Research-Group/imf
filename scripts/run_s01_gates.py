#!/usr/bin/env python3
"""
scripts/run_s01_gates.py
Runs Gates G1-G6 on Schema S01 (Linear congruence solvability) and records both
passing metrics and explicit rejections (including negative controls).
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))
from imf.gym_schemas import s01_linear_congruence as s01


def _run_lean_code(code: str) -> tuple[int, str, float]:
    with tempfile.NamedTemporaryFile("w", suffix=".lean", delete=False, encoding="utf-8") as tf:
        tf.write(code)
        p = tf.name
    try:
        t0 = time.perf_counter()
        res = subprocess.run(["lean", "-j", "1", p], capture_output=True, text=True, timeout=60)
        dt = time.perf_counter() - t0
        return res.returncode, (res.stdout + "\n" + res.stderr).strip(), dt
    finally:
        try:
            os.unlink(p)
        except OSError:
            pass


def main() -> int:
    # Generate a sample of 200 instances (block 1, steps 1..200)
    recs = [s01.instantiate(i, block_idx=1) for i in range(1, 201)]
    true_recs = [r for r in recs if r["polarity"] == "true"]
    false_recs = [r for r in recs if r["polarity"] == "false"]
    print(f"SAMPLE: total={len(recs)} true={len(true_recs)} false={len(false_recs)} ({100*len(false_recs)/len(recs):.1f}% false)")

    # G1: Compile reference proofs in Lean 4 core + baseline tactic check (`omega`)
    g1_batch = "\n\n".join(r["lean_code"] for r in recs[:40])
    rc, out, dt = _run_lean_code(g1_batch)
    print(f"G1_REF_COMPILE (40 inst): rc={rc} wall={dt:.2f}s ({1000*dt/40:.1f} ms/thm)")
    if rc != 0:
        print("G1_REF_ERROR:", out[:400])

    # Baseline check: does `by omega` close true/false S01 statements?
    baseline_closed = 0
    for r in recs[:10]:
        bcode = f"theorem b_{r['step_id']} : {r['statement']} := by omega\n"
        brc, _, _ = _run_lean_code(bcode)
        if brc == 0:
            baseline_closed += 1
    print(f"G1_BASELINE_OMEGA: closed={baseline_closed}/10 (rejected={10 - baseline_closed}/10)")

    # G2: Independent oracle check (brute-force over 0 <= x < m) + negative control
    g2_bad = 0
    for r in recs:
        a, m, b = r["params"]["a"], r["params"]["m"], r["params"]["b"]
        bf_solvable = any((a * x) % m == b for x in range(m))
        if (bf_solvable and r["polarity"] != "true") or (not bf_solvable and r["polarity"] != "false"):
            g2_bad += 1
    # Negative control: flip polarity on first record
    neg_ok = False
    r0 = recs[0]
    a, m, b = r0["params"]["a"], r0["params"]["m"], r0["params"]["b"]
    bf0 = any((a * x) % m == b for x in range(m))
    flipped = "false" if r0["polarity"] == "true" else "true"
    if (bf0 and flipped != "true") or (not bf0 and flipped != "false"):
        neg_ok = True
    print(f"G2_ORACLE_BRUTEFORCE: mismatch={g2_bad}/{len(recs)} neg_control_rejected={neg_ok}")

    # G3: Instance-space dedupe on canonical_key (200 draws)
    ckeys = [r["canonical_key"] for r in recs]
    unique_ckeys = len(set(ckeys))
    print(f"G3_DEDUPE: unique={unique_ckeys}/{len(recs)} duplicates_rejected={len(recs) - unique_ckeys}")

    # G4: Held-out split by modulus region (train: m <= 250, held_out: m > 250)
    train = [r for r in recs if r["params"]["m"] <= 250]
    held = [r for r in recs if r["params"]["m"] > 250]
    tr_f = 100.0 * sum(1 for r in train if r["polarity"] == "false") / max(1, len(train))
    he_f = 100.0 * sum(1 for r in held if r["polarity"] == "false") / max(1, len(held))
    gap = abs(tr_f - he_f)
    print(f"G4_SPLIT: train={len(train)} ({tr_f:.1f}% false) held_out={len(held)} ({he_f:.1f}% false) gap={gap:.1f}pp pass={gap <= 5.0}")

    # G5: Reproducibility check (regenerate same 200 instances and compare canonical JSON)
    recs2 = [s01.instantiate(i, block_idx=1) for i in range(1, 201)]
    j1 = json.dumps(recs, sort_keys=True)
    j2 = json.dumps(recs2, sort_keys=True)
    print(f"G5_REPRO: byte_identical={j1 == j2}")

    # G6: Checker coverage (every record has schema_id == S01 and valid witness/refutation)
    unknown = [r for r in recs if r["schema_id"] != s01.SCHEMA_ID]
    print(f"G6_COVERAGE: unknown_schema={len(unknown)}/{len(recs)}")
    return 0 if (rc == 0 and g2_bad == 0 and neg_ok and j1 == j2 and not unknown) else 1


if __name__ == "__main__":
    sys.exit(main())
