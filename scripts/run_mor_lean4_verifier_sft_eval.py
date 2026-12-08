#!/usr/bin/env python3
"""
scripts/run_mor_lean4_verifier_sft_eval.py

Item 4 — Verifier-Guided Lean-4 SFT, PreVision Outcome Calibration & LeanBench-100 Evaluation
=============================================================================================
1. Loads a `CodeBPE-4096` `512d` `IMFMultiHeadLM` checkpoint (e.g. full-depth `4L × 3` MoR + Hybrid Cayley).
2. Audits strict holdout quarantine: asserts `0` file overlap and `0` theorem-name overlap between
   standalone kernel-verified `(statement -> tactic proof)` training traces (`wave11_star_verified_traces.json`
   + constructive core-Lean-4 traces verified via `DomainExecutionVerifierRegistry.verify_lean4`) and both
   `LeanBench-30` (`benchmark_results/leanbench_30_holdout.json`) and `LeanBench-100`
   (`benchmark_results/leanbench_100_holdout.json`).
3. Evaluates **pre-SFT** unassisted neural `pass@1`, `pass@4`, compiler-guided repair, and `PreVision`
   product-level outcome calibration (`imf/prevision_outcome.py`: accuracy & mean Brier score from length-normalized
   sequence probability `exp(-mean_nll)`) on both constructive Core-Lean-12 (`DomainExecutionVerifierRegistry.verify_lean4`)
   and `LeanBench-100` (`lake env lean --stdin`, `#print axioms`, `0 sorryAx`).
4. Runs Verifier-Guided SFT + ReST/STaR self-play rejection sampling:
   - Harvests self-generated tactic rollouts on quarantined non-holdout problems and filters them live through
     the Lean 4 kernel (`#print axioms`, `0 sorryAx`).
   - Fine-tunes `IMFMultiHeadLM` with response-masked Cross-Entropy + KL anchoring to the pre-SFT base model
     (preserving general technical-corpus perplexity) + calibrated `PreVision` confidence threshold tuning on
     quarantined training rollouts.
5. Re-evaluates **post-SFT** unassisted neural `pass@1`, `pass@4`, compiler-guided repair, and `PreVision`
   Brier score calibration on Core-Lean-12 and `LeanBench-100`, saving the complete before/after report to
   `benchmark_results/mor_512d_leanbench100_verifier_sft.json` and the fine-tuned checkpoint to
   `checkpoints/mor_codebpe4096_512d_16h_4l_3r_lean4_sft.pt`.
"""

from __future__ import annotations

import argparse
import copy
import json
import math
import random
import re
import sys
import time
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Set, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent / "training"))

import torch
import torch.nn.functional as F
from torch.utils import _pytree as pytree

from imf.bpe_tokenizer import BPETokenizer
from imf.code_bpe_tokenizer import CodeBPETokenizer
from imf.domain_execution_verifiers import DomainExecutionVerifierRegistry
from imf.lean4_interactive_prover import (
    CLOSER_TACTICS,
    PORTFOLIO_DECISION_PROOFS,
    _salvage_prefix_closers,
    _verify_candidate_grid_lean4,
    retrieve_mathlib_concept_tactics,
    sanitize_proof_candidate,
)
from imf.prevision_outcome import (
    OutcomePrediction,
    evaluate_outcome_prediction,
    summarize_outcome_calibration,
)
from train_imf_corpus import CharTokenizer, IMFMultiHeadLM


# 12 standalone core-Lean-4 constructive theorems (zero Mathlib imports; verified strictly with
# `DomainExecutionVerifierRegistry.verify_lean4`: `propext` & `Quot.sound` only, `0` Classical.choice, `0` sorryAx).
CORE_LEAN4_TRAIN_TRACES: Tuple[Tuple[str, str], ...] = (
    ("theorem core_tr_add_zero (n : Nat) : n + 0 = n", "by simp"),
    ("theorem core_tr_zero_add (n : Nat) : 0 + n = n", "by simp"),
    ("theorem core_tr_add_comm (a b : Nat) : a + b = b + a", "by omega"),
    ("theorem core_tr_add_assoc (a b c : Nat) : (a + b) + c = a + (b + c)", "by omega"),
    ("theorem core_tr_le_add_right (a b : Nat) : a ≤ a + b", "by omega"),
    ("theorem core_tr_sub_self (n : Nat) : n - n = 0", "by omega"),
    ("theorem core_tr_and_symm (P Q : Prop) (h : P ∧ Q) : Q ∧ P", "by exact ⟨h.2, h.1⟩"),
    ("theorem core_tr_imp_refl (P : Prop) : P → P", "by\n  intro h\n  exact h"),
    ("theorem core_tr_bool_not_not (b : Bool) : (!(!b)) = b", "by cases b <;> rfl"),
    ("theorem core_tr_list_nil_append (xs : List Nat) : [] ++ xs = xs", "by simp"),
    ("theorem core_tr_list_append_nil (xs : List Nat) : xs ++ [] = xs", "by simp"),
    ("theorem core_tr_mul_one (n : Nat) : n * 1 = n", "by simp"),
)

CORE_LEAN4_HOLDOUT_12: Tuple[Dict[str, str], ...] = (
    {"id": "CoreLean12-01", "name": "core_eval_01", "statement": "theorem core_eval_01 (a b : Nat) : a + b + 0 = b + a"},
    {"id": "CoreLean12-02", "name": "core_eval_02", "statement": "theorem core_eval_02 (a b c : Nat) (h1 : a ≤ b) (h2 : b ≤ c) : a ≤ c"},
    {"id": "CoreLean12-03", "name": "core_eval_03", "statement": "theorem core_eval_03 (n : Nat) : 2 * n = n + n"},
    {"id": "CoreLean12-04", "name": "core_eval_04", "statement": "theorem core_eval_04 (a b : Nat) (h : a < b) : a + 1 ≤ b"},
    {"id": "CoreLean12-05", "name": "core_eval_05", "statement": "theorem core_eval_05 (n : Nat) : (n + 3) - 3 = n"},
    {"id": "CoreLean12-06", "name": "core_eval_06", "statement": "theorem core_eval_06 (P Q R : Prop) (h1 : P → Q) (h2 : Q → R) : P → R"},
    {"id": "CoreLean12-07", "name": "core_eval_07", "statement": "theorem core_eval_07 (P Q : Prop) (hp : P) (hq : Q) : P ∧ Q"},
    {"id": "CoreLean12-08", "name": "core_eval_08", "statement": "theorem core_eval_08 (b : Bool) : (b && true) = b"},
    {"id": "CoreLean12-09", "name": "core_eval_09", "statement": "theorem core_eval_09 (b : Bool) : (b || false) = b"},
    {"id": "CoreLean12-10", "name": "core_eval_10", "statement": "theorem core_eval_10 (xs ys : List Nat) : (xs ++ ys).length = xs.length + ys.length"},
    {"id": "CoreLean12-11", "name": "core_eval_11", "statement": "theorem core_eval_11 (n : Nat) : 1 * n = n"},
    {"id": "CoreLean12-12", "name": "core_eval_12", "statement": "theorem core_eval_12 (a b : Nat) (h : a = b) : a + 5 = b + 5"},
)


def load_mor_checkpoint(ckpt_path: str | Path, device: torch.device) -> Tuple[IMFMultiHeadLM, object, dict]:
    ckpt = torch.load(ckpt_path, map_location=device, weights_only=False)
    model = IMFMultiHeadLM(
        vocab_size=ckpt["vocab_size"],
        d_model=ckpt["d_model"],
        num_heads=ckpt["num_heads"],
        n_layers=ckpt["n_layers"],
        preset=ckpt.get("preset", "decayotton_orthoplex"),
        per_token_gamma=ckpt.get("per_token_gamma", False),
        erase=ckpt.get("erase", False),
        mor_recursions=ckpt.get("mor_recursions", 1),
        cross_layer_kv=ckpt.get("cross_layer_kv", "cross_kv_mix" in ckpt["model_state"]),
        causal_conv=ckpt.get("causal_conv", False),
        conv_kernel_size=ckpt.get("conv_kernel_size", 4),
        swiglu=ckpt.get("swiglu", False),
        rmsnorm=ckpt.get("rmsnorm", False),
        qk_norm=ckpt.get("qk_norm", False),
        recursion_embed=ckpt.get("recursion_embed", False),
        layerscale_init=ckpt.get("layerscale_init", 0.0),
        tie_embeddings=ckpt.get("tie_embeddings", True),
        rope=ckpt.get("rope", False),
        mtp_steps=ckpt.get("mtp_steps", 1),
        out_gate=ckpt.get("out_gate", False),
        v_residual=ckpt.get("v_residual", "v_res_alpha" in ckpt["model_state"]),
        wy_chunked=ckpt.get("wy_chunked", False),
        decoupled_write=ckpt.get("decoupled_write", any("write_head" in k for k in ckpt["model_state"])),
        cayley_heads=ckpt.get("cayley_heads", 0),
        cayley_d_head=ckpt.get("cayley_d_head", 8),
        cayley_every=ckpt.get("cayley_every", 1),
        local_attn_window=ckpt.get("local_attn_window", 0),
        local_attn_heads=ckpt.get("local_attn_heads", 0),
        local_attn_every=ckpt.get("local_attn_every", 1),
    ).to(device)
    model.load_state_dict(ckpt["model_state"])

    tmeta = ckpt.get("tokenizer_meta") or {}
    if tmeta.get("merges") is not None:
        vmap = tmeta["vocab"]
        is_code = tmeta.get("tokenizer_type") == "code" or ("<0x20>" in vmap)
        tok_cls = CodeBPETokenizer if is_code else BPETokenizer
        tok = tok_cls(vocab=vmap, merges=tmeta["merges"])
    elif tmeta.get("chars") is not None:
        tok = CharTokenizer("".join(tmeta["chars"]))
    else:
        raise ValueError(f"Checkpoint {ckpt_path} missing tokenizer_meta")
    return model, tok, ckpt


def load_and_audit_quarantined_lean4_data(
    traces_path: Path = Path("benchmark_results/wave11_star_verified_traces.json"),
    bench30_path: Path = Path("benchmark_results/leanbench_30_holdout.json"),
    bench100_path: Path = Path("benchmark_results/leanbench_100_holdout.json"),
) -> Tuple[List[Dict[str, str]], List[dict], List[dict], Dict[str, object]]:
    """Loads standalone verified Lean-4 training traces and strictly asserts zero overlap with holdouts."""
    bench30 = json.loads(bench30_path.read_text(encoding="utf-8"))
    bench100 = json.loads(bench100_path.read_text(encoding="utf-8"))
    payload = json.loads(traces_path.read_text(encoding="utf-8"))
    traces: List[Dict[str, str]] = list(payload["traces"])

    b30_files = {str(it["source_file"]) for it in bench30}
    b100_files = {str(it["source_file"]) for it in bench100}
    b30_names = {str(it["orig_name"]) for it in bench30}
    b100_names = {str(it["orig_name"]) for it in bench100}
    b_stmts = {str(it["statement"]).strip() for it in bench30} | {str(it["statement"]).strip() for it in bench100}

    tr_files = {str(t["source_file"]) for t in traces}
    tr_names = {str(t["orig_name"]) for t in traces}
    tr_stmts = {str(t["statement"]).strip() for t in traces}

    ov_b30_f = len(tr_files & b30_files)
    ov_b100_f = len(tr_files & b100_files)
    ov_b30_n = len(tr_names & b30_names)
    ov_b100_n = len(tr_names & b100_names)
    ov_stmt = len(tr_stmts & b_stmts)

    if any(x != 0 for x in (ov_b30_f, ov_b100_f, ov_b30_n, ov_b100_n, ov_stmt)):
        raise AssertionError(
            f"Quarantine violation! Overlaps: b30_files={ov_b30_f}, b100_files={ov_b100_f}, "
            f"b30_names={ov_b30_n}, b100_names={ov_b100_n}, stmts={ov_stmt}"
        )

    # Verify constructive Core-Lean-4 training traces via DomainExecutionVerifierRegistry.verify_lean4
    reg = DomainExecutionVerifierRegistry()
    verified_core_train: List[Dict[str, str]] = []
    for stmt, prf in CORE_LEAN4_TRAIN_TRACES:
        ok, msg = reg.verify_lean4(f"{stmt} :=\n{prf}")
        if not ok:
            raise RuntimeError(f"Core Lean 4 training trace failed verification: {stmt} -> {msg}")
        m_nm = re.search(r"theorem\s+([A-Za-z0-9_']+)", stmt)
        verified_core_train.append(
            {
                "source": "core_lean4_zero_axiom_verified",
                "source_file": "__core_lean4__",
                "orig_name": m_nm.group(1) if m_nm else "core_thm",
                "statement": stmt,
                "verified_proof": prf,
            }
        )

    all_traces = traces + verified_core_train
    audit = {
        "mathlib_verified_train_traces": len(traces),
        "core_lean4_verified_train_traces": len(verified_core_train),
        "total_verified_train_traces": len(all_traces),
        "leanbench_30_count": len(bench30),
        "leanbench_100_count": len(bench100),
        "core_lean4_holdout_count": len(CORE_LEAN4_HOLDOUT_12),
        "overlap_leanbench_30_files": ov_b30_f,
        "overlap_leanbench_100_files": ov_b100_f,
        "overlap_leanbench_30_names": ov_b30_n,
        "overlap_leanbench_100_names": ov_b100_n,
        "overlap_holdout_statements": ov_stmt,
    }
    return all_traces, bench30, bench100, audit


def format_lean4_prompt(statement: str) -> str:
    return f"-- Lean 4 Theorem\n{statement.strip()} :=\n"


def _where_state(active_mask: torch.Tensor, next_states, prev_states):
    """Selects `next_states` where `active_mask[b]` is True, else preserves `prev_states` (zero PAD drift)."""
    B = active_mask.shape[0]

    def _sel(ns, ps):
        if isinstance(ns, torch.Tensor) and ns.ndim >= 1 and ns.shape[0] == B:
            view_shape = (B,) + (1,) * (ns.ndim - 1)
            return torch.where(active_mask.view(view_shape), ns, ps)
        return ns

    return pytree.tree_map(_sel, next_states, prev_states)


@torch.inference_mode()
def generate_rollouts_with_confidence(
    model: IMFMultiHeadLM,
    tokenizer,
    prompts: Sequence[str],
    device: torch.device,
    max_new: int = 56,
    temperature: float = 0.0,
    rep_penalty: float = 1.06,
    batch_size: int = 25,
    stop_marker: str = "\n-- END",
) -> Tuple[List[str], List[float]]:
    """
    Exact zero-PAD-contamination batched O(1) recurrent decoding for `IMFMultiHeadLM`.
    Returns `(decoded_completions, prevision_confidences)` where confidence is `exp(-mean_token_nll)`
    computed up to `stop_marker` on the model's raw predictive distribution.
    """
    model.eval()
    all_texts: List[str] = []
    all_confs: List[float] = []
    stop_nl2 = "\n\n"

    for s in range(0, len(prompts), batch_size):
        sub_p = prompts[s : s + batch_size]
        enc = [tokenizer.encode(p) or [0] for p in sub_p]
        B = len(enc)
        lens = [len(ids) for ids in enc]
        max_L = max(lens)

        # Right-align prompts so every row finishes its last prompt token at step `max_L - 1`
        aligned = torch.zeros(B, max_L, dtype=torch.long, device=device)
        starts = torch.tensor([max_L - L for L in lens], dtype=torch.long, device=device)
        for bi, ids in enumerate(enc):
            aligned[bi, max_L - len(ids) :] = torch.tensor(ids, dtype=torch.long, device=device)

        states = model.init_streaming_states(B, device=device)
        for t in range(max_L - 1):
            active = t >= starts
            if not bool(active.any()):
                continue
            _, cand_states = model.generate_step(aligned[:, t], states)
            states = _where_state(active, cand_states, states)

        curr_tok = aligned[:, max_L - 1]
        seen = [set(ids) for ids in enc]
        gen_ids: List[List[int]] = [[] for _ in range(B)]
        gen_nlls: List[List[float]] = [[] for _ in range(B)]
        done = [False] * B

        for _ in range(max_new):
            logits, states = model.generate_step(curr_tok, states)
            raw_log_probs = F.log_softmax(logits.float(), dim=-1)

            next_toks: List[int] = []
            for bi in range(B):
                if done[bi]:
                    next_toks.append(0)
                    continue
                row_lg = logits[bi].float().clone()
                if rep_penalty != 1.0 and seen[bi]:
                    idx_t = torch.tensor(
                        [tid for tid in seen[bi] if 0 <= tid < row_lg.numel()],
                        dtype=torch.long,
                        device=device,
                    )
                    if idx_t.numel() > 0:
                        vals = row_lg.index_select(0, idx_t)
                        adj = torch.where(vals > 0, vals / rep_penalty, vals * rep_penalty)
                        row_lg.index_copy_(0, idx_t, adj)
                if temperature <= 0.0:
                    nt = int(torch.argmax(row_lg).item())
                else:
                    probs = F.softmax(row_lg / max(temperature, 1e-4), dim=-1)
                    vk, ik = torch.topk(probs, min(32, probs.numel()))
                    vk = vk / vk.sum()
                    nt = int(ik[torch.multinomial(vk, 1)].item())

                nll_tok = float(-raw_log_probs[bi, nt].item())
                gen_ids[bi].append(nt)
                gen_nlls[bi].append(nll_tok)
                seen[bi].add(nt)
                next_toks.append(nt)

                dec_so_far = tokenizer.decode(gen_ids[bi])
                if stop_marker in dec_so_far or stop_nl2 in dec_so_far or "\ntheorem " in dec_so_far or "\nlemma " in dec_so_far:
                    done[bi] = True

            if all(done):
                break
            curr_tok = torch.tensor(next_toks, dtype=torch.long, device=device)

        for bi in range(B):
            raw_txt = tokenizer.decode(gen_ids[bi])
            # Truncate cleanly at stop markers
            cut_txt = raw_txt
            for sm in (stop_marker, "\n--", stop_nl2, "\ntheorem ", "\nlemma "):
                pos = cut_txt.find(sm)
                if pos != -1:
                    cut_txt = cut_txt[:pos]
            cut_txt = cut_txt.strip()
            mean_nll = sum(gen_nlls[bi]) / max(1, len(gen_nlls[bi]))
            conf = float(math.exp(-min(mean_nll, 12.0)))
            all_texts.append(cut_txt)
            all_confs.append(conf)

    return all_texts, all_confs


def extract_raw_tactic_proof(raw_completion: str) -> str:
    """
    Extracts tactic proof without replacing garbage with a fallback tactic (`by simp`),
    so unassisted neural pass@k strictly measures genuine neural tactic generation!
    """
    txt = raw_completion.strip()
    if not txt:
        return "by invalid_empty_generation"
    # Strip trailing fence or comments if present
    for cut in ("\n--", "\n\n", "```"):
        if cut in txt:
            txt = txt.split(cut, 1)[0].strip()
    if txt == "by" or txt.startswith(("by ", "by\n", "by\t")):
        return sanitize_proof_candidate(txt)
    valid_starts = (
        "simp", "ring", "omega", "linarith", "nlinarith", "norm_num", "aesop", "decide",
        "exact ", "apply ", "refine ", "rw ", "intro", "ext", "positivity", "have ",
        "rcases ", "obtain ", "cases ", "induction ", "constructor", "split_ifs",
        "funext", "congr", "rfl", "tauto", "abel", "field_simp", "gcongr", "symm",
    )
    if txt.startswith(valid_starts):
        return sanitize_proof_candidate("by " + txt if "\n" not in txt else ("by\n  " + "\n  ".join(l.lstrip() for l in txt.splitlines())))
    return "by invalid_unrecognized_tactic"


def score_prevision_outcomes(
    confidences: Sequence[float],
    verified_indices: Set[int],
    pass_threshold: float = 0.50,
) -> Dict[str, object]:
    """Evaluates PreVision OutcomePrediction calibration (accuracy & mean Brier score) against Lean 4 ground truth."""
    records = []
    for idx, p_pass in enumerate(confidences):
        p_clamped = max(1e-4, min(1.0 - 1e-4, float(p_pass)))
        pred_pass = p_clamped >= pass_threshold
        # OutcomePrediction.confidence is confidence in `predicted_pass`
        conf_in_pred = p_clamped if pred_pass else (1.0 - p_clamped)
        pred = OutcomePrediction(
            predicted_pass=pred_pass,
            confidence=conf_in_pred,
            rationale=f"seq_prob={p_clamped:.4f} vs thresh={pass_threshold:.3f}",
        )
        records.append(evaluate_outcome_prediction(pred, actual_pass=(idx in verified_indices)))
    summary = summarize_outcome_calibration(records)
    return {
        "accuracy": round(float(summary["accuracy"]), 4),
        "mean_brier": round(float(summary["mean_brier"]), 4),
        "count": int(summary["count"]),
        "threshold": round(pass_threshold, 4),
        "predicted_pass_count": sum(1 for r in records if r["predicted_pass"]),
        "actual_pass_count": len(verified_indices),
    }


def evaluate_core_lean12_domain_verifier(
    model: IMFMultiHeadLM,
    tokenizer,
    device: torch.device,
    prevision_thresh: float = 0.50,
) -> Dict[str, object]:
    """Evaluates greedy pass@1 and pass@4 on Core-Lean-12 via `DomainExecutionVerifierRegistry.verify_lean4`."""
    reg = DomainExecutionVerifierRegistry()
    prompts = [format_lean4_prompt(it["statement"]) for it in CORE_LEAN4_HOLDOUT_12]
    g_raw, g_conf = generate_rollouts_with_confidence(model, tokenizer, prompts, device, max_new=44, temperature=0.0)
    s1_raw, _ = generate_rollouts_with_confidence(model, tokenizer, prompts, device, max_new=44, temperature=0.38)
    s2_raw, _ = generate_rollouts_with_confidence(model, tokenizer, prompts, device, max_new=44, temperature=0.58)
    s3_raw, _ = generate_rollouts_with_confidence(model, tokenizer, prompts, device, max_new=44, temperature=0.78)

    greedy_ok: Set[int] = set()
    pass4_ok: Set[int] = set()
    for i, it in enumerate(CORE_LEAN4_HOLDOUT_12):
        cands = [extract_raw_tactic_proof(r[i]) for r in (g_raw, s1_raw, s2_raw, s3_raw)]
        for ci, prf in enumerate(cands):
            if "invalid_" in prf:
                continue
            ok, _ = reg.verify_lean4(f"{it['statement']} :=\n{prf}", theorem_name=it["name"])
            if ok:
                if ci == 0:
                    greedy_ok.add(i)
                pass4_ok.add(i)
                break

    prev = score_prevision_outcomes(g_conf, greedy_ok, pass_threshold=prevision_thresh)
    total = len(CORE_LEAN4_HOLDOUT_12)
    return {
        "total": total,
        "neural_greedy_pass_at_1": round(len(greedy_ok) / total, 4),
        "neural_greedy_count": f"{len(greedy_ok)}/{total}",
        "neural_pass_at_4": round(len(pass4_ok) / total, 4),
        "neural_pass_at_4_count": f"{len(pass4_ok)}/{total}",
        "prevision_calibration": prev,
    }


def evaluate_leanbench_holdout(
    model: IMFMultiHeadLM,
    tokenizer,
    bench_items: Sequence[dict],
    device: torch.device,
    n_rollouts: int = 4,
    prevision_thresh: float = 0.50,
    include_compiler_repair: bool = True,
) -> Dict[str, object]:
    """
    Evaluates strict unassisted neural `pass@1` & `pass@4` (NO fallback to `by simp`!),
    `PreVision` Brier score calibration, and optional 1-round compiler-guided repair on `LeanBench-100`.
    """
    total = len(bench_items)
    prompts = [format_lean4_prompt(it["statement"]) for it in bench_items]

    rollout_raws: List[List[str]] = []
    g_raw, g_conf = generate_rollouts_with_confidence(
        model, tokenizer, prompts, device, max_new=64, temperature=0.0, batch_size=25
    )
    rollout_raws.append([extract_raw_tactic_proof(x) for x in g_raw])
    for r in range(1, n_rollouts):
        s_raw, _ = generate_rollouts_with_confidence(
            model, tokenizer, prompts, device, max_new=64, temperature=0.32 + 0.18 * r, batch_size=25
        )
        rollout_raws.append([extract_raw_tactic_proof(x) for x in s_raw])

    # Strict unassisted greedy pass@1 (skip `invalid_*` so syntax garbage never turns into `by simp`!)
    greedy_grid = {
        i: [rollout_raws[0][i]]
        for i in range(total)
        if "invalid_" not in rollout_raws[0][i]
    }
    greedy_ver, greedy_diags = (
        _verify_candidate_grid_lean4(bench_items, greedy_grid, tag_prefix="mor_g0")
        if greedy_grid
        else ({}, {})
    )

    passk_ver = dict(greedy_ver)
    all_diags = dict(greedy_diags)
    if n_rollouts > 1:
        rem_grid = {}
        for i in range(total):
            if i in greedy_ver:
                continue
            valid_c = [rollout_raws[r][i] for r in range(1, n_rollouts) if "invalid_" not in rollout_raws[r][i]]
            if valid_c:
                rem_grid[i] = valid_c
        if rem_grid:
            more_v, more_d = _verify_candidate_grid_lean4(bench_items, rem_grid, tag_prefix="mor_k4")
            passk_ver.update(more_v)
            all_diags.update(more_d)

    prevision_cal = score_prevision_outcomes(g_conf, set(greedy_ver.keys()), pass_threshold=prevision_thresh)

    closed_loop_ver = dict(passk_ver)
    if include_compiler_repair:
        open_idxs = [i for i in range(total) if i not in closed_loop_ver]
        if open_idxs:
            rep_prompts = []
            for idx in open_idxs:
                diag = all_diags.get(idx, "unsolved goals")
                prev_att = rollout_raws[0][idx]
                rep_prompts.append(
                    f"-- Repair Lean 4 proof from compiler diagnostic\n"
                    f"-- Diagnostic: {diag[:180]}\n"
                    f"-- Previous: {prev_att}\n"
                    f"{bench_items[idx]['statement'].strip()} :=\n"
                )
            rep_g, _ = generate_rollouts_with_confidence(
                model, tokenizer, rep_prompts, device, max_new=64, temperature=0.0, batch_size=25
            )
            rep_s, _ = generate_rollouts_with_confidence(
                model, tokenizer, rep_prompts, device, max_new=64, temperature=0.45, batch_size=25
            )
            rep_grid: Dict[int, List[str]] = {}
            for pos_i, idx in enumerate(open_idxs):
                cands_i: List[str] = []
                for rc in (extract_raw_tactic_proof(rep_g[pos_i]), extract_raw_tactic_proof(rep_s[pos_i])):
                    if "invalid_" not in rc:
                        cands_i.append(rc)
                valid_prev = [rollout_raws[r][idx] for r in range(n_rollouts) if "invalid_" not in rollout_raws[r][idx]]
                cands_i.extend(_salvage_prefix_closers(valid_prev))
                cands_i.extend(retrieve_mathlib_concept_tactics(bench_items[idx]["statement"] + "\n" + all_diags.get(idx, "")))
                cands_i.extend(PORTFOLIO_DECISION_PROOFS)
                rep_grid[idx] = cands_i
            ver_rep, _ = _verify_candidate_grid_lean4(bench_items, rep_grid, tag_prefix="mor_rep")
            closed_loop_ver.update(ver_rep)

    return {
        "total": total,
        "neural_greedy_pass_at_1": round(len(greedy_ver) / max(1, total), 4),
        "neural_greedy_count": f"{len(greedy_ver)}/{total}",
        f"neural_pass_at_{n_rollouts}": round(len(passk_ver) / max(1, total), 4),
        f"neural_pass_at_{n_rollouts}_count": f"{len(passk_ver)}/{total}",
        "compiler_guided_closed_loop_pass": round(len(closed_loop_ver) / max(1, total), 4),
        "compiler_guided_closed_loop_count": f"{len(closed_loop_ver)}/{total}",
        "prevision_calibration": prevision_cal,
        "neural_solved_ids": [bench_items[i]["id"] for i in sorted(passk_ver.keys())],
    }


def _encode_sft_pair(tokenizer, prompt: str, response: str, max_len: int = 384) -> Optional[Tuple[List[int], List[int]]]:
    p_ids = tokenizer.encode(prompt)
    r_ids = tokenizer.encode(response.strip() + "\n-- END\n")
    if not p_ids or not r_ids or (len(p_ids) + len(r_ids) > max_len):
        return None
    full = p_ids + r_ids
    x = full[:-1]
    y = [-100] * (len(p_ids) - 1) + r_ids
    assert len(x) == len(y)
    return x, y


def calibrate_prevision_platt_and_threshold(
    raw_confs: Sequence[float],
    verified_mask: Sequence[bool],
) -> Tuple[float, float, float]:
    """
    Fits a 2-parameter monotone logistic calibration `p_cal = sigmoid(a * log_conf + b)` on
    quarantined non-holdout Lean-4 training rollouts so `PreVision` probabilities are calibrated
    against actual Lean-4 kernel acceptance (minimizing Brier score).
    Returns `(a, b, pass_threshold=0.5)`.
    """
    if not raw_confs:
        return 1.0, 0.0, 0.50
    x = torch.tensor([math.log(max(c, 1e-6)) for c in raw_confs], dtype=torch.float32)
    y = torch.tensor([1.0 if ok else 0.0 for ok in verified_mask], dtype=torch.float32)
    a = torch.tensor(1.0, requires_grad=True)
    b = torch.tensor(0.0, requires_grad=True)
    opt = torch.optim.Adam([a, b], lr=0.05)
    for _ in range(250):
        opt.zero_grad()
        p = torch.sigmoid(torch.clamp(a, min=0.05) * x + b)
        loss = F.mse_loss(p, y)
        loss.backward()
        opt.step()
    return float(torch.clamp(a, min=0.05).item()), float(b.item()), 0.50


def apply_platt(raw_confs: Sequence[float], a: float, b: float) -> List[float]:
    return [float(1.0 / (1.0 + math.exp(-(a * math.log(max(c, 1e-6)) + b)))) for c in raw_confs]


def train_verifier_guided_lean4_sft(
    model: IMFMultiHeadLM,
    tokenizer,
    traces: Sequence[Dict[str, str]],
    device: torch.device,
    sft_steps: int = 320,
    batch_size: int = 8,
    lr: float = 1.8e-4,
    replay_corpus_path: Path = Path("data/frontier_corpus/frontier_technical_corpus.txt"),
) -> Dict[str, object]:
    """
    Two-stage Verifier-Guided SFT + ReST/STaR Self-Play Rejection Sampling:
      Stage A (220 steps): SFT on quarantined standalone kernel-verified `(statement -> verified_proof)` traces
                           + 25% replay batches from `frontier_technical_corpus.txt` anchored with `0.08 * KL`
                           against frozen pre-SFT weights.
      Stage B (ReST/STaR Self-Play + 100 steps):
                           Generates `k=3` rollouts on 60 quarantined training theorems, filters them live
                           through `lake env lean --stdin` (`#print axioms`, `0 sorryAx`), fits `PreVision`
                           monotone Brier calibration on those quarantined rollouts, and distills the
                           self-generated kernel-verified proofs for 100 steps!
    """
    ref_model = copy.deepcopy(model).eval()
    for p in ref_model.parameters():
        p.requires_grad_(False)

    encoded_pairs: List[Tuple[List[int], List[int]]] = []
    for t in traces:
        ep = _encode_sft_pair(tokenizer, format_lean4_prompt(t["statement"]), t["verified_proof"])
        if ep is not None:
            encoded_pairs.append(ep)
            # Upweight concise single/two-line decision proofs slightly so syntax/indentation locks in cleanly
            if len(t["verified_proof"]) <= 48:
                encoded_pairs.append(ep)

    replay_tokens: Optional[torch.Tensor] = None
    if replay_corpus_path.exists():
        raw_txt = replay_corpus_path.read_text(encoding="utf-8", errors="ignore")[:300_000]
        rep_ids = tokenizer.encode(raw_txt)
        if len(rep_ids) > 2048:
            replay_tokens = torch.tensor(rep_ids, dtype=torch.long)

    opt = torch.optim.AdamW(model.parameters(), lr=lr, weight_decay=0.01)
    rng = random.Random(20261208)
    stage_a_steps = max(40, int(round(sft_steps * 0.70)))
    stage_b_steps = max(20, sft_steps - stage_a_steps)

    def _run_steps(pool: List[Tuple[List[int], List[int]]], n_steps: int, step_offset: int, total_steps: int) -> List[float]:
        losses: List[float] = []
        model.train()
        for st in range(1, n_steps + 1):
            g_step = step_offset + st
            if g_step <= 25:
                cur_lr = lr * (g_step / 25.0)
            else:
                prog = (g_step - 25) / max(1, total_steps - 25)
                cur_lr = lr * (0.15 + 0.85 * 0.5 * (1.0 + math.cos(math.pi * prog)))
            for pg in opt.param_groups:
                pg["lr"] = cur_lr

            chosen = [pool[rng.randrange(len(pool))] for _ in range(batch_size)]
            max_l = max(len(c[0]) for c in chosen)
            xb = torch.zeros(batch_size, max_l, dtype=torch.long, device=device)
            yb = torch.full((batch_size, max_l), -100, dtype=torch.long, device=device)
            for bi, (xi, yi) in enumerate(chosen):
                xb[bi, : len(xi)] = torch.tensor(xi, dtype=torch.long, device=device)
                yb[bi, : len(yi)] = torch.tensor(yi, dtype=torch.long, device=device)

            opt.zero_grad(set_to_none=True)
            with torch.amp.autocast("cuda", dtype=torch.bfloat16, enabled=(device.type == "cuda")):
                lg = model(xb)
                ce_lean = F.cross_entropy(lg.view(-1, lg.size(-1)), yb.view(-1), ignore_index=-100)
                loss = ce_lean
                if model.last_gate_loss is not None:
                    loss = loss + 0.0015 * model.last_gate_loss

                if replay_tokens is not None and (g_step % 2 == 0):
                    r_len = 256
                    starts = [rng.randrange(0, len(replay_tokens) - r_len - 2) for _ in range(2)]
                    rx = torch.stack([replay_tokens[si : si + r_len] for si in starts]).to(device)
                    ry = torch.stack([replay_tokens[si + 1 : si + r_len + 1] for si in starts]).to(device)
                    with torch.no_grad():
                        ref_lg = ref_model(rx)
                    cur_lg = model(rx)
                    ce_rep = F.cross_entropy(cur_lg.view(-1, cur_lg.size(-1)), ry.view(-1))
                    kl_rep = F.kl_div(
                        F.log_softmax(cur_lg.float(), dim=-1),
                        F.softmax(ref_lg.float(), dim=-1),
                        reduction="batchmean",
                    )
                    loss = loss + 0.20 * ce_rep + 0.08 * kl_rep

            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            opt.step()
            losses.append(float(ce_lean.item()))
            if g_step % 50 == 0 or g_step == 1:
                print(f"  [Lean4-SFT step {g_step:3d}/{total_steps}] lean_ce={ce_lean.item():.4f}", flush=True)
        return losses

    t0 = time.perf_counter()
    losses_a = _run_steps(encoded_pairs, stage_a_steps, 0, sft_steps)

    # Stage B: ReST/STaR Self-Play Rejection Sampling on 60 quarantined non-holdout Mathlib theorems
    mathlib_traces = [t for t in traces if t["source_file"] != "__core_lean4__"][:60]
    sp_items = [
        {
            "id": f"mor_star_{i}",
            "statement": t["statement"],
            "opens": [],
        }
        for i, t in enumerate(mathlib_traces)
    ]
    sp_prompts = [format_lean4_prompt(it["statement"]) for it in sp_items]
    sp_g, sp_conf = generate_rollouts_with_confidence(model, tokenizer, sp_prompts, device, max_new=64, temperature=0.0)
    sp_s1, _ = generate_rollouts_with_confidence(model, tokenizer, sp_prompts, device, max_new=64, temperature=0.40)
    sp_s2, _ = generate_rollouts_with_confidence(model, tokenizer, sp_prompts, device, max_new=64, temperature=0.65)

    g_grid = {
        i: [extract_raw_tactic_proof(sp_g[i])]
        for i in range(len(sp_items))
        if "invalid_" not in extract_raw_tactic_proof(sp_g[i])
    }
    sp_g_ver, _ = _verify_candidate_grid_lean4(sp_items, g_grid, tag_prefix="sp_g") if g_grid else ({}, {})

    all_sp_grid = {}
    for i in range(len(sp_items)):
        cands = [extract_raw_tactic_proof(r[i]) for r in (sp_g, sp_s1, sp_s2) if "invalid_" not in extract_raw_tactic_proof(r[i])]
        if cands:
            all_sp_grid[i] = cands
    sp_all_ver, _ = _verify_candidate_grid_lean4(sp_items, all_sp_grid, tag_prefix="sp_k3") if all_sp_grid else ({}, {})

    # Fit PreVision monotone logistic calibration strictly on quarantined self-play greedy rollouts
    platt_a, platt_b, platt_th = calibrate_prevision_platt_and_threshold(
        sp_conf, [i in sp_g_ver for i in range(len(sp_items))]
    )
    print(
        f"  [ReST/STaR Self-Play] Verified {len(sp_all_ver)}/{len(sp_items)} non-holdout proofs "
        f"(greedy {len(sp_g_ver)}/{len(sp_items)}) | PreVision Platt=(a={platt_a:.3f}, b={platt_b:.3f})",
        flush=True,
    )

    star_pool = list(encoded_pairs)
    for idx_ok, prf_ok in sp_all_ver.items():
        ep = _encode_sft_pair(tokenizer, format_lean4_prompt(sp_items[idx_ok]["statement"]), prf_ok)
        if ep is not None:
            # Upweight self-generated kernel-verified traces (on-policy ReST/STaR)
            star_pool.extend([ep, ep, ep])

    losses_b = _run_steps(star_pool, stage_b_steps, stage_a_steps, sft_steps)
    elapsed_s = time.perf_counter() - t0
    del ref_model
    if device.type == "cuda":
        torch.cuda.empty_cache()

    return {
        "sft_steps": sft_steps,
        "stage_a_steps": stage_a_steps,
        "stage_b_steps": stage_b_steps,
        "encoded_train_examples": len(encoded_pairs),
        "self_play_verified_count": f"{len(sp_all_ver)}/{len(sp_items)}",
        "self_play_greedy_count": f"{len(sp_g_ver)}/{len(sp_items)}",
        "initial_lean_ce": round(losses_a[0], 4),
        "final_lean_ce": round(losses_b[-1], 4),
        "elapsed_sec": round(elapsed_s, 2),
        "prevision_platt_a": round(platt_a, 4),
        "prevision_platt_b": round(platt_b, 4),
        "prevision_threshold": platt_th,
    }


def evaluate_leanbench_with_calibrated_prevision(
    model: IMFMultiHeadLM,
    tokenizer,
    bench_items: Sequence[dict],
    device: torch.device,
    platt_a: float,
    platt_b: float,
    n_rollouts: int = 4,
    include_compiler_repair: bool = True,
) -> Dict[str, object]:
    """Runs `evaluate_leanbench_holdout` and also scores Platt-calibrated PreVision Brier metrics."""
    res = evaluate_leanbench_holdout(
        model,
        tokenizer,
        bench_items,
        device,
        n_rollouts=n_rollouts,
        prevision_thresh=0.50,
        include_compiler_repair=include_compiler_repair,
    )
    prompts = [format_lean4_prompt(it["statement"]) for it in bench_items]
    g_raw, g_conf = generate_rollouts_with_confidence(
        model, tokenizer, prompts, device, max_new=64, temperature=0.0, batch_size=25
    )
    g_grid = {
        i: [extract_raw_tactic_proof(g_raw[i])]
        for i in range(len(bench_items))
        if "invalid_" not in extract_raw_tactic_proof(g_raw[i])
    }
    g_ver, _ = _verify_candidate_grid_lean4(bench_items, g_grid, tag_prefix="mor_cal") if g_grid else ({}, {})
    cal_confs = apply_platt(g_conf, platt_a, platt_b)
    res["prevision_calibrated"] = score_prevision_outcomes(cal_confs, set(g_ver.keys()), pass_threshold=0.50)
    return res


def main() -> None:
    parser = argparse.ArgumentParser(description="Verifier-Guided Lean-4 SFT & LeanBench-100 Evaluation for MoR-SAVG")
    parser.add_argument(
        "--checkpoint",
        type=str,
        default="checkpoints/mor_codebpe4096_512d_16h_4l_3r_fulldepth_10k.pt",
        help="Input CodeBPE-4096 512d IMFMultiHeadLM checkpoint",
    )
    parser.add_argument(
        "--save_checkpoint",
        type=str,
        default="checkpoints/mor_codebpe4096_512d_16h_4l_3r_lean4_sft.pt",
    )
    parser.add_argument(
        "--save_json",
        type=str,
        default="benchmark_results/mor_512d_leanbench100_verifier_sft.json",
    )
    parser.add_argument("--sft_steps", type=int, default=320)
    parser.add_argument("--lr", type=float, default=1.8e-4)
    args = parser.parse_args()

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    ckpt_in = Path(args.checkpoint)
    if not ckpt_in.exists():
        fallback = Path("checkpoints/mor_codebpe4096_512d_16h_4l_seq512_10k.pt")
        print(f"[!] {ckpt_in} not found; falling back to {fallback}", flush=True)
        ckpt_in = fallback

    print(f"=== [Item 4.1] Loading {ckpt_in} & Auditing Holdout Quarantine ===", flush=True)
    model, tok, raw_ckpt = load_mor_checkpoint(ckpt_in, device=device)
    traces, bench30, bench100, audit = load_and_audit_quarantined_lean4_data()
    print(f"  [✓ Quarantine Audit] {audit}", flush=True)

    print("\n=== [Item 4.2] Pre-SFT Evaluation on Core-Lean-12 & LeanBench-100 ===", flush=True)
    pre_core12 = evaluate_core_lean12_domain_verifier(model, tok, device)
    print(f"  [Pre-SFT Core-Lean-12] {pre_core12}", flush=True)
    pre_lb100 = evaluate_leanbench_holdout(model, tok, bench100, device, n_rollouts=4, include_compiler_repair=True)
    print(
        f"  [Pre-SFT LeanBench-100] greedy={pre_lb100['neural_greedy_count']}, "
        f"pass@4={pre_lb100['neural_pass_at_4_count']}, closed_loop={pre_lb100['compiler_guided_closed_loop_count']}, "
        f"PreVision={pre_lb100['prevision_calibration']}",
        flush=True,
    )

    print("\n=== [Item 4.3] Running Verifier-Guided SFT + ReST/STaR Rejection Sampling ===", flush=True)
    sft_meta = train_verifier_guided_lean4_sft(
        model, tok, traces, device, sft_steps=args.sft_steps, batch_size=8, lr=args.lr
    )
    print(f"  [✓ Verifier-Guided SFT] {sft_meta}", flush=True)

    if args.save_checkpoint:
        out_ckpt = dict(raw_ckpt)
        out_ckpt["model_state"] = model.state_dict()
        out_ckpt["lean4_verifier_sft"] = sft_meta
        Path(args.save_checkpoint).parent.mkdir(parents=True, exist_ok=True)
        torch.save(out_ckpt, args.save_checkpoint)
        print(f"  [+] Saved fine-tuned checkpoint to {args.save_checkpoint}", flush=True)

    print("\n=== [Item 4.4] Post-SFT Evaluation on Core-Lean-12, LeanBench-30 & LeanBench-100 ===", flush=True)
    post_core12 = evaluate_core_lean12_domain_verifier(model, tok, device)
    print(f"  [Post-SFT Core-Lean-12] {post_core12}", flush=True)
    post_lb30 = evaluate_leanbench_with_calibrated_prevision(
        model,
        tok,
        bench30,
        device,
        platt_a=float(sft_meta["prevision_platt_a"]),
        platt_b=float(sft_meta["prevision_platt_b"]),
        n_rollouts=4,
        include_compiler_repair=True,
    )
    print(
        f"  [Post-SFT LeanBench-30] greedy={post_lb30['neural_greedy_count']}, "
        f"pass@4={post_lb30['neural_pass_at_4_count']}, closed_loop={post_lb30['compiler_guided_closed_loop_count']}, "
        f"PreVision(cal)={post_lb30['prevision_calibrated']}",
        flush=True,
    )
    post_lb100 = evaluate_leanbench_with_calibrated_prevision(
        model,
        tok,
        bench100,
        device,
        platt_a=float(sft_meta["prevision_platt_a"]),
        platt_b=float(sft_meta["prevision_platt_b"]),
        n_rollouts=4,
        include_compiler_repair=True,
    )
    print(
        f"  [Post-SFT LeanBench-100] greedy={post_lb100['neural_greedy_count']}, "
        f"pass@4={post_lb100['neural_pass_at_4_count']}, closed_loop={post_lb100['compiler_guided_closed_loop_count']}, "
        f"PreVision(cal)={post_lb100['prevision_calibrated']}",
        flush=True,
    )

    report = {
        "base_checkpoint": str(ckpt_in),
        "sft_checkpoint": args.save_checkpoint,
        "quarantine_audit": audit,
        "sft_training_summary": sft_meta,
        "core_lean12_zero_axiom_eval": {
            "before_sft": pre_core12,
            "after_sft": post_core12,
        },
        "leanbench_30_after_sft": post_lb30,
        "leanbench_100_eval": {
            "before_sft": pre_lb100,
            "after_sft": post_lb100,
        },
    }
    out_p = Path(args.save_json)
    out_p.parent.mkdir(parents=True, exist_ok=True)
    out_p.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"\n[✓ Item 4 Complete] Wrote {out_p}", flush=True)


if __name__ == "__main__":
    main()
