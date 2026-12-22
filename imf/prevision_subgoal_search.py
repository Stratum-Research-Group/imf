"""
imf/prevision_subgoal_search.py
===============================
PreVision-Guided Best-First Lean-4 Subgoal Tree Search (`PreVisionSubgoalBestFirstProver`).

Couples `IMFMultiHeadLM` (`O(1)` recurrent decoding) + calibrated `PreVision` Brier outcome
critic (`imf/prevision_outcome.py`) with live `lake env lean --stdin` `unsolved goals` extraction:
  1. Ply 0: Generates `k` neural rollouts, scores each with Platt-calibrated `PreVision` pass
     probability `p_cal = sigmoid(a * log(conf) + b)`, ranks candidates best-first, and batch-verifies
     unassisted `pass@1` and `pass@k` (`#print axioms`, `0 sorryAx`).
  2. Ply 1: Extracts live Lean-4 `unsolved goals` states from neural tactic prefixes and domain-general
     structural openers, scores every subgoal state via the model + `PreVision` value critic, pops the
     highest-priority subgoal nodes from a max-priority heap (`heapq`), and verifies subgoal closures.
  3. Ply 2: Expands top-ranked residual subgoal nodes by a second structural ply (`split_ifs`,
     `constructor`, `ring_nf`, `simp_all`) prioritized by `PreVision` value score.
"""

from __future__ import annotations

from dataclasses import dataclass, field
import heapq
import math
import re
from typing import Callable, Dict, List, Sequence, Set, Tuple

import torch

from imf.lean4_interactive_prover import (
    CLOSER_TACTICS,
    PORTFOLIO_DECISION_PROOFS,
    _probe_subgoals_lean4,
    _salvage_prefix_closers,
    _verify_candidate_grid_lean4,
    retrieve_mathlib_concept_tactics,
    sanitize_proof_candidate,
    select_structural_openers,
)
from imf.prevision_outcome import (
    OutcomePrediction,
    evaluate_outcome_prediction,
    summarize_outcome_calibration,
)


@dataclass(order=True)
class PreVisionSubgoalNode:
    """Priority-queue node ordered by descending calibrated PreVision pass probability."""

    neg_priority: float
    depth: int = field(compare=False)
    bench_idx: int = field(compare=False)
    opener_tactic: str = field(compare=False)
    unsolved_goals: str = field(compare=False)
    proposed_closer: str = field(compare=False, default="")
    calibrated_prob: float = field(compare=False, default=0.0)


def platt_calibrate_prob(raw_conf: float, platt_a: float, platt_b: float) -> float:
    z = platt_a * math.log(max(float(raw_conf), 1e-6)) + platt_b
    z = max(-30.0, min(30.0, z))
    return float(1.0 / (1.0 + math.exp(-z)))


def extract_neural_prefix_openers(tactic_proofs: Sequence[str], max_prefixes: int = 3) -> List[str]:
    """Extracts clean 1-line and 2-line tactic prefixes from neural rollouts to probe intermediate subgoals."""
    prefixes: List[str] = []
    seen: Set[str] = set()
    for prf in tactic_proofs:
        if "invalid_" in prf:
            continue
        clean = sanitize_proof_candidate(prf)
        lines = [ln.strip() for ln in clean.splitlines() if ln.strip()]
        if not lines:
            continue
        if lines[0] == "by" and len(lines) >= 2:
            body = lines[1:]
        elif lines[0].startswith("by ") and len(lines[0]) > 3:
            body = [lines[0][3:].strip()] + lines[1:]
        else:
            continue
        for k in (1, 2):
            if len(body) >= k:
                op = "\n  ".join(body[:k])
                if op not in seen and "sorry" not in op and len(op) <= 160:
                    seen.add(op)
                    prefixes.append(op)
                    if len(prefixes) >= max_prefixes:
                        return prefixes
    return prefixes


def build_ply1_candidate_openers(statement: str, neural_proofs: Sequence[str]) -> List[str]:
    """Combines neural tactic prefixes with domain-general structural openers for subgoal state probing."""
    ops: List[str] = []
    seen: Set[str] = set()

    def _add(op: str) -> None:
        s = op.strip()
        if s and s not in seen:
            seen.add(s)
            ops.append(s)

    for np in extract_neural_prefix_openers(neural_proofs, max_prefixes=2):
        _add(np)
    for sop in select_structural_openers(statement):
        _add(sop)

    # Additional general Lean-4 structural decompositions triggered by goal syntax
    if "↔" in statement:
        _add("constructor <;> intro h")
    if "∀" in statement or "→" in statement:
        _add("intros")
    if "=" in statement and ("Finset" in statement or "Set" in statement or "Function" in statement):
        _add("ext")
    if "∣" in statement:
        _add("simp only [dvd_def]")
    eq_hyps = re.findall(r"\(([a-zA-Z0-9_']+)\s*:\s*[^():]+=\s*[^():]+\)", statement)
    for h_nm in eq_hyps[:2]:
        _add(f"rw [{h_nm}]")
        _add(f"simp only [{h_nm}]")

    return ops[:5]


def score_prevision_batch(
    cal_probs: Sequence[float],
    verified_indices: Set[int],
    threshold: float = 0.50,
) -> Dict[str, object]:
    records = []
    for idx, p in enumerate(cal_probs):
        p_c = max(1e-4, min(1.0 - 1e-4, float(p)))
        pred_pass = p_c >= threshold
        conf = p_c if pred_pass else (1.0 - p_c)
        pred = OutcomePrediction(
            predicted_pass=pred_pass,
            confidence=conf,
            rationale=f"p_cal={p_c:.4f}",
        )
        records.append(evaluate_outcome_prediction(pred, actual_pass=(idx in verified_indices)))
    s = summarize_outcome_calibration(records)
    return {
        "accuracy": round(float(s["accuracy"]), 4),
        "mean_brier": round(float(s["mean_brier"]), 4),
        "count": int(s["count"]),
        "predicted_pass_count": sum(1 for r in records if r["predicted_pass"]),
        "actual_pass_count": len(verified_indices),
    }


class PreVisionSubgoalBestFirstProver:
    """
    Best-First Subgoal Prover using calibrated `PreVision` Brier probabilities as a priority-queue
    value critic over live Lean-4 `unsolved goals` states.
    """

    def __init__(
        self,
        rollout_fn: Callable[[Sequence[str], int, float], Tuple[List[str], List[float]]],
        tactic_extractor: Callable[[str], str],
        platt_a: float = 1.0,
        platt_b: float = 0.0,
        beam_width: int = 3,
    ):
        self.rollout_fn = rollout_fn
        self.extract_tactic = tactic_extractor
        self.platt_a = platt_a
        self.platt_b = platt_b
        self.beam_width = max(1, beam_width)

    def _format_root_prompt(self, statement: str) -> str:
        return f"-- Lean 4 Theorem\n{statement.strip()} :=\n"

    def _format_subgoal_prompt(self, statement: str, opener: str, unsolved_goals: str) -> str:
        return (
            f"-- Lean 4 Subgoal Closure\n"
            f"-- Unsolved goals after `{opener}`:\n"
            f"/- {unsolved_goals[:240]} -/\n"
            f"{statement.strip()} := by\n  {opener}\n"
        )

    def prove_benchmark(
        self,
        bench_items: Sequence[dict],
        n_rollouts: int = 4,
        enable_ply1: bool = True,
        enable_ply2: bool = True,
    ) -> Dict[str, object]:
        total = len(bench_items)
        root_prompts = [self._format_root_prompt(it["statement"]) for it in bench_items]

        # --- Ply 0: Neural Rollouts Ranked by Calibrated PreVision Critic ---
        rollout_proofs: List[List[str]] = []
        rollout_probs: List[List[float]] = []

        g_raw, g_conf = self.rollout_fn(root_prompts, 192, 0.0)
        g_tactics = [self.extract_tactic(x) for x in g_raw]
        g_cal = [platt_calibrate_prob(c, self.platt_a, self.platt_b) for c in g_conf]
        rollout_proofs.append(g_tactics)
        rollout_probs.append(g_cal)

        for r in range(1, n_rollouts):
            s_raw, s_conf = self.rollout_fn(root_prompts, 192, 0.30 + 0.18 * r)
            rollout_proofs.append([self.extract_tactic(x) for x in s_raw])
            rollout_probs.append([platt_calibrate_prob(c, self.platt_a, self.platt_b) for c in s_conf])

        greedy_grid = {i: [g_tactics[i]] for i in range(total) if "invalid_" not in g_tactics[i]}
        greedy_ver, greedy_diags = (
            _verify_candidate_grid_lean4(bench_items, greedy_grid, tag_prefix="pv_g0")
            if greedy_grid
            else ({}, {})
        )

        # Best-of-k ranked strictly by PreVision calibrated confidence (zero duplicate Lean-4 verification!)
        pv_rerank_ver: Dict[int, str] = {}
        pv_diff_top1_grid: Dict[int, List[str]] = {}
        top1_choice_by_i: Dict[int, str] = {}
        for i in range(total):
            scored = sorted(
                [(rollout_probs[r][i], rollout_proofs[r][i]) for r in range(n_rollouts) if "invalid_" not in rollout_proofs[r][i]],
                key=lambda pair: pair[0],
                reverse=True,
            )
            if not scored:
                continue
            top1_prf = sanitize_proof_candidate(scored[0][1])
            top1_choice_by_i[i] = top1_prf
            g_clean = sanitize_proof_candidate(g_tactics[i]) if "invalid_" not in g_tactics[i] else ""
            if top1_prf == g_clean:
                if i in greedy_ver:
                    pv_rerank_ver[i] = greedy_ver[i]
            else:
                pv_diff_top1_grid[i] = [top1_prf]

        if pv_diff_top1_grid:
            diff_ver, _ = _verify_candidate_grid_lean4(bench_items, pv_diff_top1_grid, tag_prefix="pv_top1")
            pv_rerank_ver.update(diff_ver)

        passk_ver = dict(greedy_ver)
        passk_ver.update(pv_rerank_ver)
        all_diags = dict(greedy_diags)

        rem_passk_grid: Dict[int, List[str]] = {}
        for i in range(total):
            if i in passk_ver:
                continue
            already = set()
            if "invalid_" not in g_tactics[i]:
                already.add(sanitize_proof_candidate(g_tactics[i]))
            if i in top1_choice_by_i:
                already.add(top1_choice_by_i[i])
            others: List[str] = []
            for r in range(1, n_rollouts):
                if "invalid_" in rollout_proofs[r][i]:
                    continue
                sc_r = sanitize_proof_candidate(rollout_proofs[r][i])
                if sc_r not in already:
                    already.add(sc_r)
                    others.append(sc_r)
            if others:
                rem_passk_grid[i] = others

        if rem_passk_grid:
            more_v, more_d = _verify_candidate_grid_lean4(bench_items, rem_passk_grid, tag_prefix="pv_k4")
            passk_ver.update(more_v)
            all_diags.update(more_d)

        prevision_cal = score_prevision_batch(g_cal, set(greedy_ver.keys()), threshold=0.50)

        solved: Dict[int, str] = dict(passk_ver)
        tested: Dict[int, Set[str]] = {
            i: {sanitize_proof_candidate(rollout_proofs[r][i]) for r in range(n_rollouts) if "invalid_" not in rollout_proofs[r][i]}
            for i in range(total)
        }

        # --- Ply 1: Live Lean-4 `unsolved goals` Extraction + PreVision Priority-Queue Best-First Expansion ---
        open_idxs = [i for i in range(total) if i not in solved] if enable_ply1 else []
        pq_nodes_scored = 0
        pq_nodes_expanded = 0
        top_ply1_nodes: Dict[int, PreVisionSubgoalNode] = {}

        if open_idxs:
            openers_map = {
                idx: build_ply1_candidate_openers(
                    bench_items[idx]["statement"],
                    [rollout_proofs[r][idx] for r in range(n_rollouts)],
                )
                for idx in open_idxs
            }
            subgoals_map = _probe_subgoals_lean4(bench_items, openers_map)

            sg_prompts: List[str] = []
            sg_meta: List[Tuple[int, str, str]] = []
            for idx, pairs in sorted(subgoals_map.items()):
                for op_txt, g_txt in pairs:
                    sg_meta.append((idx, op_txt, g_txt))
                    sg_prompts.append(self._format_subgoal_prompt(bench_items[idx]["statement"], op_txt, g_txt))

            sg_gens, sg_confs = self.rollout_fn(sg_prompts, 128, 0.0) if sg_prompts else ([], [])

            # Build global & per-theorem PreVision priority queues (heapq min-heap on -priority)
            per_thm_heaps: Dict[int, List[PreVisionSubgoalNode]] = {}
            for k_i, (idx, op_txt, g_txt) in enumerate(sg_meta):
                p_cal = platt_calibrate_prob(sg_confs[k_i], self.platt_a, self.platt_b)
                # Favor concise remaining goal states (fewer subgoal `⊢` turnstiles) + high PreVision p_cal
                n_turnstiles = max(1, g_txt.count("⊢"))
                priority = p_cal * (0.94 ** 1) * (1.0 / (1.0 + 0.12 * (n_turnstiles - 1)))
                node = PreVisionSubgoalNode(
                    neg_priority=-priority,
                    depth=1,
                    bench_idx=idx,
                    opener_tactic=op_txt,
                    unsolved_goals=g_txt,
                    proposed_closer=sg_gens[k_i],
                    calibrated_prob=p_cal,
                )
                heapq.heappush(per_thm_heaps.setdefault(idx, []), node)
                pq_nodes_scored += 1

            ply1_grid: Dict[int, List[str]] = {}
            for idx in open_idxs:
                cands_i: List[str] = []
                heap_i = per_thm_heaps.get(idx, [])
                popped = 0
                while heap_i and popped < self.beam_width:
                    nd = heapq.heappop(heap_i)
                    if popped == 0:
                        top_ply1_nodes[idx] = nd
                    popped += 1
                    pq_nodes_expanded += 1

                    # 1. Model's subgoal-conditioned closer
                    cl_clean = sanitize_proof_candidate(nd.proposed_closer)
                    if cl_clean.startswith("by"):
                        cl_clean = cl_clean[2:].strip()
                    if cl_clean:
                        cands_i.append(f"by\n  {nd.opener_tactic}\n  {cl_clean}")
                    # 2. All-subgoal tactical closers on this PreVision-selected subgoal node
                    for cl in CLOSER_TACTICS:
                        cands_i.append(f"by\n  {nd.opener_tactic} <;> {cl}")
                        cands_i.append(f"by\n  {nd.opener_tactic}\n  all_goals simp_all\n  all_goals {cl}")
                    # 3. Subgoal-state-triggered upstream Mathlib retrieval
                    cands_i.extend(retrieve_mathlib_concept_tactics(bench_items[idx]["statement"] + "\n" + nd.unsolved_goals))

                # Also include prefix salvage & standard decision tactics
                valid_prev = [rollout_proofs[r][idx] for r in range(n_rollouts) if "invalid_" not in rollout_proofs[r][idx]]
                cands_i.extend(_salvage_prefix_closers(valid_prev))
                cands_i.extend(retrieve_mathlib_concept_tactics(bench_items[idx]["statement"] + "\n" + all_diags.get(idx, "")))
                cands_i.extend(PORTFOLIO_DECISION_PROOFS)

                fresh = []
                for c in cands_i:
                    sc = sanitize_proof_candidate(c)
                    if sc not in tested[idx]:
                        tested[idx].add(sc)
                        fresh.append(sc)
                if fresh:
                    ply1_grid[idx] = fresh

            if ply1_grid:
                ver_p1, _ = _verify_candidate_grid_lean4(bench_items, ply1_grid, tag_prefix="pv_p1")
                solved.update(ver_p1)

        # --- Ply 2: 2nd-Ply Subgoal Expansion on Top-PreVision Residual Nodes ---
        rem_ply2 = [i for i in range(total) if i not in solved and i in top_ply1_nodes]
        if enable_ply2 and rem_ply2:
            ply2_openers: Dict[int, List[str]] = {}
            for idx in rem_ply2:
                base_op = top_ply1_nodes[idx].opener_tactic
                g1 = top_ply1_nodes[idx].unsolved_goals
                sub_ops = [f"{base_op}\n  simp_all"]
                if "if " in g1 or "ite" in g1:
                    sub_ops.insert(0, f"{base_op}\n  split_ifs")
                if "∧" in g1 or "↔" in g1:
                    sub_ops.insert(0, f"{base_op}\n  constructor")
                if "+" in g1 or "*" in g1 or "^" in g1:
                    sub_ops.append(f"{base_op}\n  ring_nf")
                ply2_openers[idx] = sub_ops[:2]

            sg2_map = _probe_subgoals_lean4(bench_items, ply2_openers)
            if sg2_map:
                p2_prompts: List[str] = []
                p2_meta: List[Tuple[int, str, str]] = []
                for idx, pairs in sorted(sg2_map.items()):
                    for op2, g2 in pairs:
                        p2_meta.append((idx, op2, g2))
                        p2_prompts.append(self._format_subgoal_prompt(bench_items[idx]["statement"], op2, g2))
                p2_gens, p2_confs = self.rollout_fn(p2_prompts, 112, 0.0) if p2_prompts else ([], [])

                p2_heaps: Dict[int, List[PreVisionSubgoalNode]] = {}
                for k_i, (idx, op2, g2) in enumerate(p2_meta):
                    p_cal2 = platt_calibrate_prob(p2_confs[k_i], self.platt_a, self.platt_b)
                    prio2 = p_cal2 * (0.94 ** 2)
                    heapq.heappush(
                        p2_heaps.setdefault(idx, []),
                        PreVisionSubgoalNode(
                            neg_priority=-prio2,
                            depth=2,
                            bench_idx=idx,
                            opener_tactic=op2,
                            unsolved_goals=g2,
                            proposed_closer=p2_gens[k_i],
                            calibrated_prob=p_cal2,
                        ),
                    )
                    pq_nodes_scored += 1

                ply2_grid: Dict[int, List[str]] = {}
                for idx, h2 in p2_heaps.items():
                    cands2: List[str] = []
                    if h2:
                        nd2 = heapq.heappop(h2)
                        pq_nodes_expanded += 1
                        cl2 = sanitize_proof_candidate(nd2.proposed_closer)
                        if cl2.startswith("by"):
                            cl2 = cl2[2:].strip()
                        if cl2:
                            cands2.append(f"by\n  {nd2.opener_tactic}\n  {cl2}")
                        for cl in CLOSER_TACTICS:
                            cands2.append(f"by\n  {nd2.opener_tactic}\n  all_goals {cl}")
                    fresh2 = [sanitize_proof_candidate(c) for c in cands2 if sanitize_proof_candidate(c) not in tested[idx]]
                    for f2 in fresh2:
                        tested[idx].add(f2)
                    if fresh2:
                        ply2_grid[idx] = fresh2

                if ply2_grid:
                    ver_p2, _ = _verify_candidate_grid_lean4(bench_items, ply2_grid, tag_prefix="pv_p2")
                    solved.update(ver_p2)

        return {
            "total": total,
            "neural_greedy_pass_at_1": round(len(greedy_ver) / max(1, total), 4),
            "neural_greedy_count": f"{len(greedy_ver)}/{total}",
            "prevision_reranked_top1_pass": round(len(pv_rerank_ver) / max(1, total), 4),
            "prevision_reranked_top1_count": f"{len(pv_rerank_ver)}/{total}",
            f"neural_pass_at_{n_rollouts}": round(len(passk_ver) / max(1, total), 4),
            f"neural_pass_at_{n_rollouts}_count": f"{len(passk_ver)}/{total}",
            "prevision_best_first_subgoal_pass": round(len(solved) / max(1, total), 4),
            "prevision_best_first_subgoal_count": f"{len(solved)}/{total}",
            "priority_queue_nodes_scored": pq_nodes_scored,
            "priority_queue_nodes_expanded": pq_nodes_expanded,
            "prevision_calibration": prevision_cal,
            "verified_proofs_by_idx": {int(k): v for k, v in solved.items()},
            "neural_verified_by_idx": {int(k): v for k, v in passk_ver.items()},
        }
