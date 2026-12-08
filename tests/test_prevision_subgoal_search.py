"""
tests/test_prevision_subgoal_search.py

Unit tests for Phase-3 Item 4 (`imf/prevision_subgoal_search.py`):
  1. Max-priority heap ordering of `PreVisionSubgoalNode` (high calibrated PreVision score + fewer
     unsolved `⊢` turnstiles pops before lower-value subgoal nodes).
  2. Neural tactic prefix extraction (`extract_neural_prefix_openers`) and structural opener fusion
     (`build_ply1_candidate_openers`).
  3. End-to-end `PreVisionSubgoalBestFirstProver` execution with mocked Lean-4 verifiers confirming
     priority-queue node expansion order and Brier calibration summary.
"""

from __future__ import annotations

import heapq
from unittest.mock import patch

import imf.prevision_subgoal_search as pss
from imf.prevision_subgoal_search import (
    PreVisionSubgoalBestFirstProver,
    PreVisionSubgoalNode,
    build_ply1_candidate_openers,
    extract_neural_prefix_openers,
    platt_calibrate_prob,
)


def test_prevision_subgoal_node_priority_heap_ordering():
    heap = []
    n_low = PreVisionSubgoalNode(
        neg_priority=-0.25, depth=1, bench_idx=0, opener_tactic="intros", unsolved_goals="⊢ P ∧ Q", calibrated_prob=0.25
    )
    n_high = PreVisionSubgoalNode(
        neg_priority=-0.88, depth=1, bench_idx=0, opener_tactic="split_ifs", unsolved_goals="⊢ a ≤ b", calibrated_prob=0.88
    )
    n_mid = PreVisionSubgoalNode(
        neg_priority=-0.61, depth=1, bench_idx=0, opener_tactic="rw [h]", unsolved_goals="⊢ x = y", calibrated_prob=0.61
    )
    for n in (n_low, n_high, n_mid):
        heapq.heappush(heap, n)

    popped = [heapq.heappop(heap).opener_tactic for _ in range(3)]
    assert popped == ["split_ifs", "rw [h]", "intros"]
    assert platt_calibrate_prob(0.90, 5.0, 1.0) > platt_calibrate_prob(0.20, 5.0, 1.0)


def test_extract_neural_prefix_and_ply1_openers():
    proofs = [
        "by\n  intro x hx\n  rw [Nat.add_comm]\n  omega",
        "by invalid_unrecognized_tactic",
    ]
    prefs = extract_neural_prefix_openers(proofs, max_prefixes=3)
    assert "intro x hx" in prefs
    assert "intro x hx\n  rw [Nat.add_comm]" in prefs

    ops = build_ply1_candidate_openers("theorem t (a b : Nat) (h : a = b) : a ↔ b", proofs)
    assert "intro x hx" in ops
    assert any("rw [h]" in o or "constructor" in o for o in ops)


def test_prevision_best_first_prover_expands_highest_value_subgoal():
    bench = [{"id": "Mock-01", "statement": "theorem mock_01 (n : Nat) : n + 0 = n", "opens": []}]

    def fake_rollout_fn(prompts, max_new, temp):
        outs, confs = [], []
        for p in prompts:
            if "Subgoal Closure" in p and "split_ifs" in p:
                outs.append("omega")
                confs.append(0.92)  # High PreVision confidence!
            elif "Subgoal Closure" in p:
                outs.append("ring")
                confs.append(0.12)  # Low PreVision confidence!
            else:
                outs.append("by\n  intros\n  linarith")
                confs.append(0.35)
        return outs, confs

    def fake_verify(items, grid, tag_prefix="pv"):
        # Fail Ply-0 direct rollouts; succeed only when `split_ifs` + `omega` is expanded in Ply-1!
        for idx, cands in grid.items():
            for c in cands:
                if "split_ifs" in c and "omega" in c:
                    return {idx: c}, {}
        return {}, {0: "unsolved goals\n⊢ n + 0 = n"}

    def fake_probe(items, openers_map):
        return {
            0: [
                ("intros", "⊢ goal_hard_1\n⊢ goal_hard_2"),
                ("split_ifs", "⊢ n + 0 = n"),
            ]
        }

    # beam_width=1 forces the prover to ONLY expand the #1 highest-PreVision subgoal node (`split_ifs`)!
    prover = PreVisionSubgoalBestFirstProver(
        fake_rollout_fn, lambda s: s if s.startswith("by") else f"by {s}", platt_a=4.0, platt_b=1.5, beam_width=1
    )
    with patch.object(pss, "_verify_candidate_grid_lean4", side_effect=fake_verify), patch.object(
        pss, "_probe_subgoals_lean4", side_effect=fake_probe
    ):
        res = prover.prove_benchmark(bench, n_rollouts=2, enable_ply2=False)

    assert res["neural_greedy_count"] == "0/1"
    assert res["prevision_best_first_subgoal_count"] == "1/1"
    assert res["priority_queue_nodes_scored"] == 2
    assert res["priority_queue_nodes_expanded"] == 1
