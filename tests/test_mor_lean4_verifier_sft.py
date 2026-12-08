"""
tests/test_mor_lean4_verifier_sft.py

Unit tests for Item 4 (`scripts/run_mor_lean4_verifier_sft_eval.py`):
  1. Holdout quarantine audit (`0` overlap with `LeanBench-30` and `LeanBench-100`).
  2. Zero-PAD-drift batched O(1) recurrent rollout parity (`B=3` variable-length prompts == `B=1`).
  3. Strict unassisted tactic extraction & PreVision Brier calibration.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts" / "training"))

import torch

from run_mor_lean4_verifier_sft_eval import (
    apply_platt,
    calibrate_prevision_platt_and_threshold,
    extract_raw_tactic_proof,
    generate_rollouts_with_confidence,
    load_and_audit_quarantined_lean4_data,
    score_prevision_outcomes,
)
from train_imf_corpus import CharTokenizer, IMFMultiHeadLM


def test_quarantine_audit_zero_holdout_overlap():
    traces, b30, b100, audit = load_and_audit_quarantined_lean4_data()
    assert len(b30) == 30
    assert len(b100) == 100
    assert len(traces) >= 250
    assert audit["overlap_leanbench_30_files"] == 0
    assert audit["overlap_leanbench_100_files"] == 0
    assert audit["overlap_leanbench_30_names"] == 0
    assert audit["overlap_leanbench_100_names"] == 0
    assert audit["overlap_holdout_statements"] == 0


def test_batched_recurrent_rollout_exact_parity_vs_single():
    torch.manual_seed(123)
    tok = CharTokenizer("abcdefghijklmnopqrstuvwxyz _:\n+-=0123456789()")
    model = IMFMultiHeadLM(
        vocab_size=tok.vocab_size,
        d_model=64,
        num_heads=4,
        n_layers=2,
        per_token_gamma=True,
        erase=True,
        mor_recursions=2,
        causal_conv=True,
        swiglu=True,
        rmsnorm=True,
        cayley_heads=2,
        cayley_d_head=8,
    )
    prompts = [
        "thm a :",
        "theorem longer_name (x : nat) : x + 0 = x :=",
        "lemma mid (a b : nat) :",
    ]
    batched_txt, batched_conf = generate_rollouts_with_confidence(
        model, tok, prompts, torch.device("cpu"), max_new=12, temperature=0.0, rep_penalty=1.0, batch_size=3
    )
    for i, p in enumerate(prompts):
        s_txt, s_conf = generate_rollouts_with_confidence(
            model, tok, [p], torch.device("cpu"), max_new=12, temperature=0.0, rep_penalty=1.0, batch_size=1
        )
        assert batched_txt[i] == s_txt[0]
        assert abs(batched_conf[i] - s_conf[0]) < 1e-5


def test_strict_tactic_extraction_and_prevision_brier():
    assert extract_raw_tactic_proof("by linarith") == "by linarith"
    assert extract_raw_tactic_proof("omega") == "by omega"
    assert "invalid_" in extract_raw_tactic_proof("def foo := 42")
    assert "invalid_" in extract_raw_tactic_proof("")

    raw_c = [0.85, 0.80, 0.72, 0.65, 0.25, 0.15]
    ok_mask = [True, False, False, False, False, False]
    uncal = score_prevision_outcomes(raw_c, {0}, pass_threshold=0.50)
    a, b, th = calibrate_prevision_platt_and_threshold(raw_c, ok_mask)
    cal = score_prevision_outcomes(apply_platt(raw_c, a, b), {0}, pass_threshold=th)
    assert cal["mean_brier"] <= uncal["mean_brier"]
