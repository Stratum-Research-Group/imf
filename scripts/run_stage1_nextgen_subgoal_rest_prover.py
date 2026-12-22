#!/usr/bin/env python3
"""
scripts/run_stage1_nextgen_subgoal_rest_prover.py
=================================================
Stage 1: Breaking the `27/100` `LeanBench-100` Prover Ceiling via 4-Format Quarantined
Premise-RAG + Live `unsolved goals` Subgoal Decomposition + On-Policy ReST Self-Play.

Root-cause diagnosis closed by this pipeline:
  1. `max_new=88` truncation: `66.3%` (`423/638`) of multi-line Mathlib proofs in `wave12_star_r2_traces.json`
     exceed 88 `lean4_to_ascii` tokens (median `128`, p75 `206`, p90 `252`), causing mid-tactic truncation
     and silent collapse to `"by simp"`. Upgraded to `max_new=224` (`subgoal_max_new=144`) with prefix-preserving
     sanitization and PreVision token-logprob Brier confidence ranking.
  2. Training-inference prompt mismatch: `82.0%` (`523/638`) of verified multi-line Mathlib proofs call
     qualified upstream Mathlib lemmas, yet prior `stage2_clean_sft_and_star` trained ONLY on Format 1
     (`Prove the following Lean 4 theorem:\n{stmt} :=`), never once exposing the model to:
       - Format 2 (Upstream `.lake/packages/mathlib` Premise-RAG prompt -> verified proof),
       - Format 3 (1st/2nd-ply tactic prefix + real `lake env lean` `unsolved goals` state -> closing tactics),
       - Format 4 (On-policy failing neural attempt + real Lean 4 compiler diagnostic + upstream premises -> verified proof).
  3. Three-arm attribution discipline (`0%` holdout peeking / `0%` overlap with `LeanBench-30` & `LeanBench-100`):
       - Arm P (`portfolio_only=True`, `0` neural tokens): Static Mathlib decision/concept/structural portfolio.
       - Arm N (`include_portfolio=False`, `0` portfolio tactics): Pure neural policy + upstream Mathlib premise-RAG
         + neural compiler-diagnostic repair + PreVision-ranked neural 2-ply `unsolved goals` subgoal tree search.
       - Arm H (`include_portfolio=True`): Hybrid neural + portfolio closed-loop, reporting explicit set differences
         `solved(Arm H) \\ solved(Arm P)` and `solved(Arm N) \\ solved(Arm P)` plus two-clock timings
         (`neural_search_time_sec` vs. `lean_kernel_verify_time_sec`).

Writes strictly to new artifact & checkpoint paths (never overwriting `clean_sft.imf`):
  - `benchmark_results/stage1_quarantined_subgoal_star_traces.json`
  - `checkpoints/imf_nextgen_clutch_768d_clean_star_r3.imf`
  - `benchmark_results/stage1_leanbench100_subgoal_rest_ablation.json`
"""

from __future__ import annotations

import argparse
import gc
import json
import math
import os
import random
import re
import sys
import time
from pathlib import Path
from typing import Dict, List, Set, Tuple

os.environ.setdefault("PYTORCH_CUDA_ALLOC_CONF", "expandable_segments:True")
os.environ.setdefault("OMP_NUM_THREADS", "2")
os.environ.setdefault("MKL_NUM_THREADS", "2")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import torch

torch.set_num_threads(2)

from imf.clutch_inspector import audit_router_and_init_gate
from imf.code_bpe_tokenizer import CodeBPETokenizer
from imf.lean4_interactive_prover import (
    CompilerGuidedLean4Prover,
    _probe_subgoals_lean4,
    _verify_candidate_grid_lean4,
    lean4_to_ascii,
    sanitize_proof_candidate,
)
from imf.mathlib_premise_index import get_upstream_mathlib_index
from imf.nextgen_blackwell_ops import blackwell_cross_entropy
from imf.nextgen_polytope_lm import IMFNextGenPolytopeLM
from imf.spectral_diagnostics import check_collapse
from scripts.run_all_8_clutch_upgrades import set_model_rope_base
from scripts.run_proper_381m_pipeline import (
    build_full_untruncated_corpus,
    eval_lm_ppl,
    eval_sft_loss,
    save_imf_atomic,
)
from scripts.run_wave2_1b_and_pal import _encode_pair, build_strict_holdout_buckets
from scripts.run_wave3_isotropy_corpus_drafter import (
    harvest_quarantined_python_functions,
    measure_pooled_spectral,
    synthesize_verified_word_problem_pal_curriculum,
)
from scripts.run_wave5_prover_slerp_drafter import harvest_dual_format_signature_pairs
from scripts.run_wave8_product_leech_prover_doctest_audit import (
    harvest_wave8_doctest_and_repair_curriculum,
)
from scripts.run_wave11_star_leanbench100_leech24_plq import (
    _batch_verify_standalone_lean4,
)
from train_nextgen_polytope_lm import _stratified_chunk_split


CLEAN_SFT_BASE_IMF = Path("checkpoints/imf_nextgen_clutch_768d_clean_sft.imf")
CLEAN_STAR_R3_IMF = Path("checkpoints/imf_nextgen_clutch_768d_clean_star_r3.imf")
STAGE1_TRACES_JSON = Path("benchmark_results/stage1_quarantined_subgoal_star_traces.json")
STAGE1_ABLATION_JSON = Path("benchmark_results/stage1_leanbench100_subgoal_rest_ablation.json")


def _normalize_stmt_key(stmt: str) -> str:
    """Normalizes theorem header name & whitespace so statement-overlap checks catch renamed clones."""
    s = re.sub(r"^((?:noncomputable\s+)?(?:theorem|lemma)\s+)[A-Za-z0-9_.']+", r"\1_THM_", stmt.strip())
    return re.sub(r"\s+", " ", s)


def assert_zero_holdout_overlap(
    traces: List[Dict[str, object]],
    bench30: List[Dict[str, object]],
    bench100: List[Dict[str, object]],
) -> Dict[str, int]:
    """Programmatically asserts strictly 0% file, theorem-name, and normalized-statement overlap with holdouts."""
    b30_files = {str(it["source_file"]) for it in bench30}
    b100_files = {str(it["source_file"]) for it in bench100}
    hold_names = {str(it["orig_name"]) for it in (bench30 + bench100)}
    hold_stmts = {_normalize_stmt_key(str(it["statement"])) for it in (bench30 + bench100)}

    tr_files = {str(t["source_file"]) for t in traces}
    tr_names = {str(t["orig_name"]) for t in traces}
    tr_stmts = {_normalize_stmt_key(str(t["statement"])) for t in traces}

    ov_f30 = len(tr_files & b30_files)
    ov_f100 = len(tr_files & b100_files)
    ov_nm = len(tr_names & hold_names)
    ov_st = len(tr_stmts & hold_stmts)
    assert ov_f30 == 0, f"Quarantine violation: {ov_f30} overlapping LeanBench-30 files!"
    assert ov_f100 == 0, f"Quarantine violation: {ov_f100} overlapping LeanBench-100 files!"
    assert ov_nm == 0, f"Quarantine violation: {ov_nm} overlapping holdout theorem names!"
    assert ov_st == 0, f"Quarantine violation: {ov_st} overlapping normalized holdout statements!"
    return {
        "overlap_leanbench_30_files": ov_f30,
        "overlap_leanbench_100_files": ov_f100,
        "overlap_holdout_names": ov_nm,
        "overlap_holdout_normalized_statements": ov_st,
    }


def _harvest_upstream_mathlib_standalone_multiline(
    banned_names: Set[str],
    banned_norm_stmts: Set[str],
    max_candidates: int = 900,
    max_verified: int = 320,
) -> List[Dict[str, object]]:
    """
    Harvests standalone multi-line (`2..8` tactic lines) theorems strictly from upstream
    `.lake/packages/mathlib/Mathlib/**/*.lean` (zero `variable` reliance, standalone-verified
    under `import Mathlib` + `#print axioms` with `0 sorryAx`).
    """
    mathlib_root = Path(".lake/packages/mathlib/Mathlib")
    if not mathlib_root.exists():
        return []
    decl_re = re.compile(r"^(?:protected\s+|noncomputable\s+)*(?:theorem|lemma)\s+([A-Za-z0-9_']+)\b")
    all_files = sorted(mathlib_root.rglob("*.lean"))
    rng_m = random.Random(20261221)
    rng_m.shuffle(all_files)

    cands: List[Dict[str, object]] = []
    for p in all_files:
        try:
            txt = p.read_text(encoding="utf-8", errors="ignore")
        except Exception:
            continue
        if "sorry" in txt or "variable " in txt or "variables " in txt:
            continue
        lines = txt.splitlines()
        opens = [
            ln.strip()
            for ln in lines
            if ln.strip().startswith("open ") and "scoped" not in ln and len(ln.strip()) <= 80
        ][:3]
        ns_stack: List[str] = []
        for ln in lines:
            m_ns = re.match(r"^\s*namespace\s+([A-Za-z0-9_.']+)\s*$", ln)
            if m_ns:
                ns_stack.append(m_ns.group(1))
        extra_opens = [f"open {ns}" for ns in ns_stack[:2]]
        file_opens = list(dict.fromkeys(opens + extra_opens))[:4]

        f_hits = 0
        for blk in re.split(r"\n\s*\n", txt):
            b = blk.strip()
            if b.startswith("/--") and "-/" in b:
                b = b.split("-/", 1)[1].strip()
            b = re.sub(r"^(?:@\[[^\]]*\]\s*)+", "", b).strip()
            m_d = decl_re.match(b)
            if not m_d:
                continue
            nm = m_d.group(1)
            if nm in banned_names:
                continue
            idx_by = b.find(" := by")
            if idx_by == -1:
                continue
            stmt_raw = re.sub(r"^(?:protected\s+)+", "", b[:idx_by].strip())
            if not (22 <= len(stmt_raw) <= 320):
                continue
            norm_k = _normalize_stmt_key(stmt_raw)
            if norm_k in banned_norm_stmts:
                continue
            prf_raw = b[idx_by + 3 :].strip()
            for stop_tok in ("\ntheorem ", "\nlemma ", "\ndef ", "\nend ", "\n/--", "\n@", "\ninstance "):
                if stop_tok in prf_raw:
                    prf_raw = prf_raw.split(stop_tok, 1)[0].strip()
            prf_lines = [ln for ln in prf_raw.splitlines() if ln.strip()]
            if not (2 <= len(prf_lines) <= 8 and 14 <= len(prf_raw) <= 420):
                continue
            cands.append(
                {
                    "source_file": f"upstream_mathlib/{p.relative_to(mathlib_root)}",
                    "orig_name": nm,
                    "statement": stmt_raw,
                    "reference_proof": prf_raw,
                    "opens": file_opens,
                }
            )
            f_hits += 1
            if f_hits >= 4 or len(cands) >= max_candidates:
                break
        if len(cands) >= max_candidates:
            break

    if not cands:
        return []
    print(
        f"  [Upstream Mathlib Harvest] Verifying {len(cands)} multi-line standalone candidates in `lake env lean`...",
        flush=True,
    )
    ver = _batch_verify_standalone_lean4(
        cands, chunk_size=18, max_verified=max_verified, max_per_file=4, tag="up_ml"
    )
    return [
        {
            "source": "upstream_mathlib_v433_multiline_verified",
            "source_file": str(it["source_file"]),
            "orig_name": str(it["orig_name"]),
            "statement": str(it["statement"]),
            "opens": list(it.get("opens", [])),  # type: ignore[arg-type]
            "verified_proof": sanitize_proof_candidate(str(it["reference_proof"])),
        }
        for it in ver
    ]


def build_or_load_stage1_quarantined_4format_dataset(
    bench30: List[Dict[str, object]],
    bench100: List[Dict[str, object]],
    base_model: IMFNextGenPolytopeLM,
    tok: CodeBPETokenizer,
    device: torch.device,
    seq_len: int = 512,
) -> Tuple[List[Tuple[List[int], List[int]]], Dict[str, object]]:
    """
    Constructs (or loads from `STAGE1_TRACES_JSON`) the 4-format quarantined Lean 4 prover curriculum:
      - Format 1 (`direct`): `Prove the following Lean 4 theorem:\n{stmt} :=` -> `{proof}`
      - Format 2 (`premise_rag`): `Prove the following Lean 4 theorem using upstream Mathlib lemmas (...):\n{stmt} :=` -> `{proof}`
      - Format 3 (`subgoal_closure`): Real `lake env lean` `unsolved goals` extracted at 1st/2nd tactic prefix of verified multi-line proofs -> `{remaining_closing_tactics}`
      - Format 4 (`diagnostic_repair_and_rest`): On-policy `Clean 381M` failing rollout + real Lean 4 compiler error + upstream Mathlib lemmas -> `{verified_proof}` (plus newly solved on-policy self-play proofs!).
    """
    up_idx = get_upstream_mathlib_index()
    up_idx.ensure_loaded()

    b30_files = {str(it["source_file"]) for it in bench30}
    b100_files = {str(it["source_file"]) for it in bench100}
    banned_files = b30_files | b100_files
    banned_names = {str(it["orig_name"]) for it in (bench30 + bench100)}
    banned_stmts = {_normalize_stmt_key(str(it["statement"])) for it in (bench30 + bench100)}

    if STAGE1_TRACES_JSON.exists():
        payload = json.loads(STAGE1_TRACES_JSON.read_text(encoding="utf-8"))
        base_traces = payload.get("base_traces", [])
        raw_pairs = payload.get("formatted_pairs", [])
        if len(base_traces) >= 1100 and len(raw_pairs) >= 2500:
            ov = assert_zero_holdout_overlap(base_traces, bench30, bench100)
            enc_pairs = [
                ep
                for item in raw_pairs
                if (
                    ep := _encode_pair(
                        tok,
                        lean4_to_ascii(str(item["prompt"])),
                        lean4_to_ascii(str(item["response"])),
                        seq_len=seq_len,
                    )
                )
                is not None
            ]
            audit = dict(payload.get("audit", {}))
            audit.update(ov)
            audit["encoded_pairs_count"] = len(enc_pairs)
            print(f"[Stage 1 Dataset] Loaded cached quarantined 4-format dataset: {audit}", flush=True)
            return enc_pairs, audit

    print("\n=== [Stage 1.1] Building Quarantined 4-Format Premise-RAG + Subgoal + ReST Dataset ===", flush=True)
    dedup_traces: List[Dict[str, object]] = []
    seen_norm: Set[str] = set()

    seed_files = (
        Path("benchmark_results/wave12_star_r2_traces.json"),
        Path("benchmark_results/phase3_quarantined_lean4_1k_traces.json"),
        Path("benchmark_results/wave11_star_verified_traces.json"),
    )
    for sp in seed_files:
        if not sp.exists():
            continue
        rows = json.loads(sp.read_text(encoding="utf-8")).get("traces", [])
        for r in rows:
            sf = str(r.get("source_file", ""))
            nm = str(r.get("orig_name", ""))
            st = str(r.get("statement", "")).strip()
            pf = sanitize_proof_candidate(str(r.get("verified_proof", "")).strip())
            nk = _normalize_stmt_key(st)
            if (
                not st
                or not pf
                or sf in banned_files
                or nm in banned_names
                or nk in banned_stmts
                or nk in seen_norm
                or "sorry" in pf
            ):
                continue
            seen_norm.add(nk)
            dedup_traces.append(
                {
                    "source": str(r.get("source", sp.stem)),
                    "source_file": sf,
                    "orig_name": nm,
                    "statement": st,
                    "opens": list(r.get("opens", [])),
                    "verified_proof": pf,
                }
            )

    # Harvest additional standalone-verified multi-line theorems strictly from upstream `.lake/packages/mathlib`
    up_extra = _harvest_upstream_mathlib_standalone_multiline(
        banned_names=banned_names,
        banned_norm_stmts=banned_stmts | seen_norm,
        max_candidates=900,
        max_verified=320,
    )
    for ut in up_extra:
        nk = _normalize_stmt_key(str(ut["statement"]))
        if nk not in seen_norm and nk not in banned_stmts:
            seen_norm.add(nk)
            dedup_traces.append(ut)

    ov_audit = assert_zero_holdout_overlap(dedup_traces, bench30, bench100)
    print(f"  [Quarantine PASS] {len(dedup_traces)} unique verified standalone theorems ({ov_audit})", flush=True)

    formatted_pairs: List[Dict[str, str]] = []
    n_fmt1 = 0
    n_fmt2 = 0
    n_fmt3 = 0
    n_fmt4_repair = 0
    n_fmt4_selfplay = 0

    # Formats 1 & 2: Direct + Upstream Mathlib Premise-RAG
    multiline_indices: List[int] = []
    for idx, tr in enumerate(dedup_traces):
        stmt_s = str(tr["statement"])
        prf_s = str(tr["verified_proof"])
        formatted_pairs.append(
            {
                "format": "direct",
                "prompt": f"Prove the following Lean 4 theorem:\n{stmt_s} :=",
                "response": prf_s,
            }
        )
        n_fmt1 += 1

        lemmas = up_idx.retrieve_premises(stmt_s, top_k=8)
        if lemmas:
            formatted_pairs.append(
                {
                    "format": "premise_rag",
                    "prompt": (
                        f"Prove the following Lean 4 theorem using upstream Mathlib lemmas ({', '.join(lemmas)}):\n"
                        f"{stmt_s} :="
                    ),
                    "response": prf_s,
                }
            )
            n_fmt2 += 1

        p_lines = [ln for ln in prf_s.splitlines() if ln.strip()]
        if len(p_lines) >= 3 and p_lines[0].strip() == "by":
            multiline_indices.append(idx)

    # Format 3: Live `lake env lean` `unsolved goals` extraction on multi-line verified proofs!
    probe_slice = multiline_indices[:420]
    probe_items: List[Dict[str, object]] = []
    openers_by_local: Dict[int, List[str]] = {}
    closers_lookup: Dict[Tuple[int, str], str] = {}
    for loc_i, g_idx in enumerate(probe_slice):
        tr = dedup_traces[g_idx]
        p_lines = [ln.strip() for ln in str(tr["verified_proof"]).splitlines() if ln.strip()]
        body = p_lines[1:]  # lines after `by`
        probe_items.append(
            {
                "id": f"sg_tr_{loc_i}",
                "statement": tr["statement"],
                "opens": tr.get("opens", []),
            }
        )
        ops_loc: List[str] = []
        for cut in (1, 2):
            if len(body) > cut:
                op_str = "\n  ".join(body[:cut])
                rem_str = "by\n  " + "\n  ".join(body[cut:])
                if len(op_str) <= 200 and op_str not in ops_loc:
                    ops_loc.append(op_str)
                    closers_lookup[(loc_i, op_str)] = rem_str
        if ops_loc:
            openers_by_local[loc_i] = ops_loc

    print(
        f"  [Format 3 Subgoal Probe] Extracting live `unsolved goals` across {len(openers_by_local)} multi-line theorems...",
        flush=True,
    )
    sg_extracted = _probe_subgoals_lean4(probe_items, openers_by_local)
    for loc_i, pairs_sg in sorted(sg_extracted.items()):
        stmt_s = str(probe_items[loc_i]["statement"])
        for op_txt, g_txt in pairs_sg:
            rem_proof = closers_lookup.get((loc_i, op_txt))
            if not rem_proof:
                continue
            sg_lemmas = up_idx.retrieve_premises(stmt_s + "\n" + g_txt, top_k=6)
            lm_line = (f"Upstream Mathlib lemmas: {', '.join(sg_lemmas)}\n") if sg_lemmas else ""
            formatted_pairs.append(
                {
                    "format": "subgoal_closure",
                    "prompt": (
                        f"Close the remaining Lean 4 subgoal(s) after `{op_txt}`:\n"
                        f"{lm_line}"
                        f"Theorem:\n{stmt_s} :=\n"
                        f"Unsolved goal state:\n{g_txt[:300]}\n"
                        f"Closing tactic(s):"
                    ),
                    "response": rem_proof,
                }
            )
            n_fmt3 += 1

    # Format 4: On-policy ReST self-play + compiler-diagnostic repair on 240 quarantined multi-line theorems
    rng_sp = random.Random(20261222)
    sp_candidates = list(multiline_indices)
    rng_sp.shuffle(sp_candidates)
    sp_indices = sp_candidates[:240]
    sp_bench = [
        {
            "id": f"rest_q_{k}",
            "statement": dedup_traces[g_idx]["statement"],
            "opens": dedup_traces[g_idx].get("opens", []),
            "_global_idx": g_idx,
        }
        for k, g_idx in enumerate(sp_indices)
    ]
    if sp_bench:
        print(
            f"  [Format 4 On-Policy ReST] Rolling out `Clean 381M` (`max_new=224`) on {len(sp_bench)} quarantined multi-line theorems...",
            flush=True,
        )
        prover = CompilerGuidedLean4Prover(base_model, tok, device)
        sp_prompts = [f"Prove the following Lean 4 theorem:\n{it['statement']} :=" for it in sp_bench]
        g_outs, _ = prover._batch_generate_with_confidence(sp_prompts, max_new=224, temp=0.0, rep_pen=1.06)
        s_outs, _ = prover._batch_generate_with_confidence(
            [
                (
                    f"Prove the following Lean 4 theorem using upstream Mathlib lemmas "
                    f"({', '.join(up_idx.retrieve_premises(str(it['statement']), top_k=8))}):\n{it['statement']} :="
                )
                for it in sp_bench
            ],
            max_new=224,
            temp=0.25,
            rep_pen=1.08,
        )
        ver_g, diag_g = _verify_candidate_grid_lean4(
            sp_bench, {i: [g_outs[i]] for i in range(len(sp_bench))}, tag_prefix="rest_g"
        )
        ver_s, _ = _verify_candidate_grid_lean4(
            sp_bench,
            {i: [s_outs[i]] for i in range(len(sp_bench)) if i not in ver_g},
            tag_prefix="rest_s",
        )
        on_policy_solved = dict(ver_g)
        on_policy_solved.update(ver_s)

        for loc_k, it in enumerate(sp_bench):
            g_idx = int(it["_global_idx"])
            stmt_s = str(it["statement"])
            ref_prf = str(dedup_traces[g_idx]["verified_proof"])
            if loc_k in on_policy_solved:
                # Reinforce model's own shorter/cleaner kernel-verified proof!
                own_prf = on_policy_solved[loc_k]
                formatted_pairs.append(
                    {
                        "format": "on_policy_rest_selfplay",
                        "prompt": f"Prove the following Lean 4 theorem:\n{stmt_s} :=",
                        "response": own_prf,
                    }
                )
                lemmas = up_idx.retrieve_premises(stmt_s, top_k=8)
                if lemmas:
                    formatted_pairs.append(
                        {
                            "format": "on_policy_rest_selfplay_rag",
                            "prompt": (
                                f"Prove the following Lean 4 theorem using upstream Mathlib lemmas ({', '.join(lemmas)}):\n"
                                f"{stmt_s} :="
                            ),
                            "response": own_prf,
                        }
                    )
                n_fmt4_selfplay += 1
            else:
                # Pair model's actual failing rollout + real Lean 4 compiler error -> verified proof!
                diag = diag_g.get(loc_k, "unsolved goals")
                prev_att = sanitize_proof_candidate(g_outs[loc_k])
                up_lemmas = up_idx.retrieve_premises(stmt_s + "\n" + diag, top_k=8)
                lemma_hint = ("\nUpstream Mathlib lemmas: " + ", ".join(up_lemmas)) if up_lemmas else ""
                formatted_pairs.append(
                    {
                        "format": "on_policy_diagnostic_repair",
                        "prompt": (
                            f"Repair this Lean 4 tactic proof using the compiler diagnostic.{lemma_hint}\n"
                            f"Theorem:\n{stmt_s} :=\n"
                            f"Previous attempt:\n{prev_att}\n"
                            f"Compiler diagnostic:\n{diag[:260]}\n"
                            f"Corrected proof (starting with `by`):"
                        ),
                        "response": ref_prf,
                    }
                )
                n_fmt4_repair += 1

    audit = {
        "unique_verified_theorems": len(dedup_traces),
        "upstream_mathlib_extra_verified": len(up_extra),
        "format1_direct_count": n_fmt1,
        "format2_premise_rag_count": n_fmt2,
        "format3_live_subgoal_closure_count": n_fmt3,
        "format4_on_policy_selfplay_solved": f"{n_fmt4_selfplay}/{len(sp_bench)}",
        "format4_on_policy_diagnostic_repair_count": n_fmt4_repair,
        "total_formatted_pairs": len(formatted_pairs),
        **ov_audit,
    }
    STAGE1_TRACES_JSON.write_text(
        json.dumps(
            {
                "audit": audit,
                "base_traces": dedup_traces,
                "formatted_pairs": formatted_pairs,
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )

    enc_pairs = [
        ep
        for item in formatted_pairs
        if (
            ep := _encode_pair(
                tok,
                lean4_to_ascii(item["prompt"]),
                lean4_to_ascii(item["response"]),
                seq_len=seq_len,
            )
        )
        is not None
    ]
    audit["encoded_pairs_count"] = len(enc_pairs)
    print(f"[✓ Stage 1.1] Saved 4-format quarantined dataset to {STAGE1_TRACES_JSON}: {audit}", flush=True)
    return enc_pairs, audit


def finetune_stage1_subgoal_rest_381m(
    tok: CodeBPETokenizer,
    val_tokens: torch.Tensor,
    thresh_768: dict,
    lean_4fmt_enc: List[Tuple[List[int], List[int]]],
    bench30: List[Dict[str, object]],
    bench100: List[Dict[str, object]],
    device: torch.device,
    steps: int = 640,
    batch_size: int = 12,
    seq_len: int = 512,
    force_retrain: bool = False,
) -> Dict[str, object]:
    """
    Fine-tunes `CLEAN_SFT_BASE_IMF` -> `CLEAN_STAR_R3_IMF` (`60%` 4-format Lean/Subgoal/ReST + `40%`
    quarantined Python/PAL replay, `isotropy_weight = 0.15`, zero-mean `update_router_biases`),
    additionally running a Round-2 on-policy ReST self-play harvest at midpoint (`step == steps // 2`)
    on 160 fresh quarantined theorems so the policy bootstraps on its own newly acquired premise-RAG
    and subgoal-closure trajectories. Enforces `audit_router_and_init_gate(raise_on_fail=True)` (`8/8`
    experts across all 12 layers, `0` violations) and `SpectralMonitor` collapse check before saving.
    """
    buckets = build_strict_holdout_buckets(tok, seq_len=seq_len)
    if CLEAN_STAR_R3_IMF.exists() and not force_retrain:
        print(f"[Stage 1.2] Found existing Stage-1 checkpoint: {CLEAN_STAR_R3_IMF}", flush=True)
        m_chk = IMFNextGenPolytopeLM.from_imf_checkpoint(str(CLEAN_STAR_R3_IMF), device=device)
        rg = audit_router_and_init_gate(m_chk, probe_n=4096, seq_len=128, raise_on_fail=True, device=device)
        _, lm_ppl = eval_lm_ppl(m_chk, val_tokens, device, seq_len=seq_len)
        _, sft_ppl = eval_sft_loss(m_chk, buckets["val"], device)
        sp = measure_pooled_spectral(m_chk, val_tokens, device)
        del m_chk
        torch.cuda.empty_cache()
        return {
            "status": "loaded_existing",
            "checkpoint": str(CLEAN_STAR_R3_IMF),
            "val_lm_ppl": round(lm_ppl, 4),
            "val_sft_ppl": round(sft_ppl, 4),
            "effective_rank": round(float(sp["effective_rank"]), 2),
            "router_gate_summary": rg["summary"],
            "tok_embed_std": rg["tok_embed_std"],
        }

    print(
        f"\n=== [Stage 1.2] Fine-Tuning Clean 381M on 4-Format Premise-RAG + Subgoal + ReST ({steps} steps @ B={batch_size}) ===",
        flush=True,
    )
    w8_pairs, _ = harvest_wave8_doctest_and_repair_curriculum()
    py_extra = harvest_quarantined_python_functions()
    sig_pairs = harvest_dual_format_signature_pairs()
    pal_extra = synthesize_verified_word_problem_pal_curriculum(n_problems=1600)

    w8_enc = [ep for q, a in w8_pairs if (ep := _encode_pair(tok, q, a, seq_len=seq_len)) is not None]
    py_enc = [ep for q, a in (py_extra + sig_pairs) if (ep := _encode_pair(tok, q, a, seq_len=seq_len)) is not None]
    pal_enc = [ep for q, a in pal_extra if (ep := _encode_pair(tok, q, a, seq_len=seq_len)) is not None]

    code_pool = buckets["code"] + py_enc + w8_enc
    pal_pool = buckets["math_pal"] + pal_enc
    lean_pool = list(lean_4fmt_enc) + buckets["lean_instr"][:600]

    model = IMFNextGenPolytopeLM.from_imf_checkpoint(str(CLEAN_SFT_BASE_IMF), device="cpu").float().to(device)
    set_model_rope_base(model, rope_base=50000.0, max_seq_len=2048)
    model.lean4_ascii_bridge = True  # type: ignore[attr-defined]
    model.isotropy_weight = 0.15

    _, base_lm_ppl = eval_lm_ppl(model, val_tokens, device, seq_len=seq_len)
    _, base_sft_ppl = eval_sft_loss(model, buckets["val"], device)
    print(
        f"  Base `clean_sft.imf`: lm_ppl={base_lm_ppl:.4f}, sft_ppl={base_sft_ppl:.4f} | "
        f"lean_4fmt_pool={len(lean_pool):,}, code_replay={len(code_pool):,}, pal_replay={len(pal_pool):,}",
        flush=True,
    )

    lr_muon_ft = 0.00095
    lr_adamw_ft = 8.5e-5
    warmup = 50
    opt = model.make_optimizer(lr_muon=lr_muon_ft, lr_adamw=lr_adamw_ft)
    rng = random.Random(20261223)
    history: List[Dict[str, object]] = []
    rest_r2_added = 0

    # Prepare midpoint quarantined theorems for Round-2 on-policy ReST self-play
    saved_payload = json.loads(STAGE1_TRACES_JSON.read_text(encoding="utf-8"))
    base_traces = saved_payload.get("base_traces", [])
    assert_zero_holdout_overlap(base_traces, bench30, bench100)
    up_idx = get_upstream_mathlib_index()

    model.train()
    for stp in range(1, steps + 1):
        lr_m = (
            (stp / float(warmup))
            if stp <= warmup
            else (0.15 + 0.85 * 0.5 * (1.0 + math.cos(math.pi * ((stp - warmup) / max(1, steps - warmup)))))
        )
        for pg in opt.param_groups:
            if pg.get("kind") == "muon":
                pg["lr_muon"] = lr_muon_ft * lr_m
            else:
                pg["lr_adamw"] = lr_adamw_ft * lr_m
                if "lr" in pg:
                    pg["lr"] = lr_adamw_ft * lr_m

        # 60% 4-format Lean/Subgoal/ReST (7/12), 25% Code/Doctest replay (3/12), 17% Math PAL replay (2/12)
        n_lean = 7
        n_code = 3
        n_pal = batch_size - n_lean - n_code
        batch = (
            [lean_pool[rng.randrange(len(lean_pool))] for _ in range(n_lean)]
            + [code_pool[rng.randrange(len(code_pool))] for _ in range(n_code)]
            + [pal_pool[rng.randrange(len(pal_pool))] for _ in range(n_pal)]
        )[:batch_size]

        xb = torch.tensor([it[0] for it in batch], dtype=torch.long, device=device)
        yb = torch.tensor([it[1] for it in batch], dtype=torch.long, device=device)

        opt.zero_grad(set_to_none=True)
        with torch.amp.autocast("cuda", dtype=torch.bfloat16):
            lg, mt = model(xb)
            ce = blackwell_cross_entropy(lg, yb, ignore_index=-100)
            loss = ce + mt["aux_loss"] + model.isotropy_weight * mt["isotropy_loss"]
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        opt.step()
        model.update_router_biases(gamma=0.08)

        # Midpoint Round-2 On-Policy ReST Self-Play Harvest (strictly quarantined!)
        if stp == steps // 2 and len(base_traces) >= 160:
            model.eval()
            r2_slice_raw = base_traces[-160:]
            r2_items = [
                {
                    "id": f"r2_mid_{i}",
                    "statement": t["statement"],
                    "opens": t.get("opens", []),
                }
                for i, t in enumerate(r2_slice_raw)
            ]
            prover_mid = CompilerGuidedLean4Prover(model, tok, device)
            r2_res = prover_mid.prove_benchmark(
                r2_items,
                n_model_rollouts=2,
                repair_rounds=1,
                include_portfolio=False,
                max_new_tokens=224,
                subgoal_max_new_tokens=144,
            )
            ver_by_id: Dict[str, str] = r2_res.get("verified_proofs_by_id", {})  # type: ignore[assignment]
            for i, it_m in enumerate(r2_items):
                pid = str(it_m["id"])
                if pid not in ver_by_id:
                    continue
                st_m = str(it_m["statement"])
                pf_m = ver_by_id[pid]
                lms = up_idx.retrieve_premises(st_m, top_k=8)
                for q_m in (
                    f"Prove the following Lean 4 theorem:\n{st_m} :=",
                    (
                        f"Prove the following Lean 4 theorem using upstream Mathlib lemmas ({', '.join(lms)}):\n{st_m} :="
                        if lms
                        else ""
                    ),
                ):
                    if not q_m:
                        continue
                    ep_m = _encode_pair(tok, lean4_to_ascii(q_m), lean4_to_ascii(pf_m), seq_len=seq_len)
                    if ep_m is not None:
                        # Upweight fresh Round-2 neural-only self-play wins 4x in second half!
                        for _ in range(4):
                            lean_pool.append(ep_m)
                        rest_r2_added += 1
            print(
                f"  [Midpoint ReST R2 @ step {stp}] Pure neural `Arm N` solved {r2_res['compiler_guided_closed_loop_count']} "
                f"quarantined theorems -> added {rest_r2_added}x4 on-policy pairs!",
                flush=True,
            )
            model.train()

        if stp % 160 == 0 or stp == steps:
            s_ce, s_ppl = eval_sft_loss(model, buckets["val"], device)
            l_ce, l_ppl = eval_lm_ppl(model, val_tokens, device, seq_len=seq_len)
            rg = audit_router_and_init_gate(model, probe_n=4096, seq_len=128, raise_on_fail=False, device=device)
            rec = {
                "step": stp,
                "sft_val_ce": round(s_ce, 4),
                "sft_val_ppl": round(s_ppl, 4),
                "lm_val_ce": round(l_ce, 4),
                "lm_val_ppl": round(l_ppl, 4),
                "router_gate_passed": bool(rg["passed"]),
                "min_active_experts": rg["summary"]["min_active_experts"],
                "max_modal_pair_share": rg["summary"]["max_modal_pair_token_share"],
                "min_raw_logit_std": rg["summary"]["min_raw_logit_token_std_mean"],
                "max_upstream_h_moe_cos": rg["summary"]["max_upstream_h_moe_cos"],
                "tok_embed_std": rg["tok_embed_std"],
            }
            history.append(rec)
            print(
                f"  [Stage 1.2 step {stp:3d}/{steps}] sft_ppl={s_ppl:.4f} lm_ppl={l_ppl:.4f} | "
                f"gate={'PASS' if rg['passed'] else 'FAIL'} (act>={rg['summary']['min_active_experts']}/8, "
                f"max_cos={rg['summary']['max_upstream_h_moe_cos']:.4f}, emb_std={rg['tok_embed_std']:.4f})",
                flush=True,
            )
            model.train()

    del opt
    gc.collect()
    torch.cuda.empty_cache()

    # Mandatory pre-export Router & Init Gate (`8/8` experts across all 12 layers, `0` violations) + SpectralMonitor
    rg_final = audit_router_and_init_gate(model, probe_n=4096, seq_len=128, raise_on_fail=True, device=device)
    sp = measure_pooled_spectral(model, val_tokens, device)
    col = check_collapse({k: sp[k] for k in thresh_768}, thresh_768)
    assert not any(col.values()), f"SpectralMonitor blocked collapse on Clean 381M STaR-R3: {col}"

    _, final_lm_ppl = eval_lm_ppl(model, val_tokens, device, seq_len=seq_len)
    _, final_sft_ppl = eval_sft_loss(model, buckets["val"], device)

    cfg_r3 = {
        "architecture": "IMFNextGenPolytopeLM",
        "d_model": 768,
        "num_layers": 12,
        "num_heads": 8,
        "num_experts": 8,
        "top_k": 2,
        "vocab_size": model.vocab_size,
        "max_seq_len": 2048,
        "rope_base": 50000.0,
        "use_symplectic_clutch": True,
        "use_block_diagonal_clutch": True,
        "lean4_ascii_bridge": True,
        "clean_from_scratch": True,
        "stage": "clean_stage1_4format_subgoal_rest_r3_381m",
        "lm_val_ppl": round(final_lm_ppl, 4),
        "sft_val_ppl": round(final_sft_ppl, 4),
        "router_gate_passed": True,
    }
    save_imf_atomic(model, CLEAN_STAR_R3_IMF, cfg_r3)
    del model
    gc.collect()
    torch.cuda.empty_cache()

    return {
        "status": "trained",
        "base_checkpoint": str(CLEAN_SFT_BASE_IMF),
        "checkpoint": str(CLEAN_STAR_R3_IMF),
        "steps": steps,
        "midpoint_rest_r2_pairs_added": rest_r2_added,
        "base_val_lm_ppl": round(base_lm_ppl, 4),
        "base_val_sft_ppl": round(base_sft_ppl, 4),
        "val_lm_ppl": round(final_lm_ppl, 4),
        "val_sft_ppl": round(final_sft_ppl, 4),
        "spectral_monitor": {
            "effective_rank": round(float(sp["effective_rank"]), 2),
            "participation_ratio": round(float(sp["participation_ratio"]), 2),
            "top1_ratio": round(float(sp["top1_ratio"]), 4),
            "collapse_free": True,
        },
        "tok_embed_std": rg_final["tok_embed_std"],
        "router_gate_summary": rg_final["summary"],
        "per_layer_active_experts": [int(l["active_experts"]) for l in rg_final["layers"]],
        "history": history,
    }


def evaluate_three_arms_on_holdouts(
    tok: CodeBPETokenizer,
    bench30: List[Dict[str, object]],
    bench100: List[Dict[str, object]],
    device: torch.device,
    n_rollouts: int = 4,
    partial_out_path: Path | None = None,
    ds_audit: Dict[str, object] | None = None,
    ft_report: Dict[str, object] | None = None,
    t0: float = 0.0,
) -> Dict[str, object]:
    """
    Runs the strict 3-arm attribution study on `LeanBench-100` (and `LeanBench-30`), checkpointing
    completed arms incrementally to `partial_out_path` so no verified arm is ever re-run needlessly:
      - Arm P (`portfolio_only`, `0` neural tokens)
      - Baseline `clean_sft.imf` (`max_new=224`): Arm N (`neural_only`)
      - Trained `clean_star_r3.imf` (`max_new=224`): Arm N (`neural_only`) and Arm H (`hybrid`)
    Computes exact set differences `solved(Arm H) \\ solved(Arm P)` and `solved(Arm N) \\ solved(Arm P)`.
    """
    print("\n=== [Stage 1.3] Three-Arm Attribution Benchmark on `LeanBench-100` & `LeanBench-30` ===", flush=True)
    saved_arms100: Dict[str, Dict[str, object]] = {}
    saved_arms30: Dict[str, Dict[str, object]] = {}
    if partial_out_path is not None and partial_out_path.exists():
        try:
            prev = json.loads(partial_out_path.read_text(encoding="utf-8")).get("three_arm_holdout_evaluation", {})
            saved_arms100 = dict(prev.get("leanbench_100_arms", {}))
            saved_arms30 = dict(prev.get("leanbench_30_arms", {}))
        except Exception:
            pass

    def _strip_proofs(d: Dict[str, object]) -> Dict[str, object]:
        return {k: v for k, v in d.items() if k != "verified_proofs_by_id"}

    def _checkpoint_partial() -> None:
        if partial_out_path is None:
            return
        snap = {
            "dataset_quarantine_and_4format_audit": ds_audit or {},
            "stage1_finetune_clean_star_r3": ft_report or {},
            "three_arm_holdout_evaluation": {
                "leanbench_100_arms": saved_arms100,
                "leanbench_30_arms": saved_arms30,
            },
            "total_elapsed_sec": round(time.perf_counter() - t0, 2) if t0 else 0.0,
        }
        partial_out_path.write_text(json.dumps(snap, indent=2) + "\n", encoding="utf-8")

    null_prover = CompilerGuidedLean4Prover(None, tok, device)

    if "arm_p_portfolio_only" in saved_arms100 and "arm_p_portfolio_only" in saved_arms30:
        arm_p_100 = saved_arms100["arm_p_portfolio_only"]
        arm_p_30 = saved_arms30["arm_p_portfolio_only"]
        print(f"  -> [1/4] Loaded cached Arm P: LB100={arm_p_100['compiler_guided_closed_loop_count']}", flush=True)
    else:
        print("  -> [1/4] Evaluating Arm P (`portfolio_only=True`, 0 neural tokens)...", flush=True)
        arm_p_100 = null_prover.prove_benchmark(bench100, portfolio_only=True)
        arm_p_30 = null_prover.prove_benchmark(bench30, portfolio_only=True)
        saved_arms100["arm_p_portfolio_only"] = _strip_proofs(arm_p_100)
        saved_arms30["arm_p_portfolio_only"] = _strip_proofs(arm_p_30)
        _checkpoint_partial()
    p100_ids = set(arm_p_100["solved_theorem_ids"])  # type: ignore[arg-type]
    print(
        f"     Arm P: LB100={arm_p_100['compiler_guided_closed_loop_count']} "
        f"(kernel={arm_p_100['lean_kernel_verify_time_sec']}s), LB30={arm_p_30['compiler_guided_closed_loop_count']}",
        flush=True,
    )

    if "base_clean_sft_arm_n_max224" in saved_arms100:
        base_arm_n_100 = saved_arms100["base_clean_sft_arm_n_max224"]
        print(f"  -> [2/4] Loaded cached Base `clean_sft.imf` Arm N: {base_arm_n_100['compiler_guided_closed_loop_count']}", flush=True)
    else:
        print("  -> [2/4] Evaluating Pre-Training Baseline `clean_sft.imf` Arm N (`include_portfolio=False`, max_new=224)...", flush=True)
        m_base = IMFNextGenPolytopeLM.from_imf_checkpoint(str(CLEAN_SFT_BASE_IMF), device=device)
        prover_base = CompilerGuidedLean4Prover(m_base, tok, device)
        base_arm_n_100 = prover_base.prove_benchmark(
            bench100,
            n_model_rollouts=n_rollouts,
            repair_rounds=1,
            include_portfolio=False,
            max_new_tokens=224,
            subgoal_max_new_tokens=144,
        )
        del m_base
        gc.collect()
        torch.cuda.empty_cache()
        saved_arms100["base_clean_sft_arm_n_max224"] = _strip_proofs(base_arm_n_100)
        _checkpoint_partial()
    base_n_ids = set(base_arm_n_100["solved_theorem_ids"])  # type: ignore[arg-type]
    print(
        f"     Base `clean_sft.imf` Arm N: greedy={base_arm_n_100['neural_greedy_count']}, "
        f"pass@{n_rollouts}={base_arm_n_100[f'neural_pass_at_{n_rollouts}_count']}, "
        f"neural_closed_loop={base_arm_n_100['compiler_guided_closed_loop_count']} "
        f"(net over Arm P = {len(base_n_ids - p100_ids)})",
        flush=True,
    )

    m_r3 = IMFNextGenPolytopeLM.from_imf_checkpoint(str(CLEAN_STAR_R3_IMF), device=device)
    rg_r3 = audit_router_and_init_gate(m_r3, probe_n=4096, seq_len=128, raise_on_fail=True, device=device)
    prover_r3 = CompilerGuidedLean4Prover(m_r3, tok, device)

    if "trained_star_r3_arm_n_neural_only" in saved_arms100 and "trained_star_r3_arm_n_neural_only" in saved_arms30:
        arm_n_100 = saved_arms100["trained_star_r3_arm_n_neural_only"]
        arm_n_30 = saved_arms30["trained_star_r3_arm_n_neural_only"]
    else:
        print("  -> [3/4] Evaluating `clean_star_r3.imf` Arm N (`include_portfolio=False`, 0 portfolio tactics)...", flush=True)
        arm_n_100 = prover_r3.prove_benchmark(
            bench100,
            n_model_rollouts=n_rollouts,
            repair_rounds=2,
            include_portfolio=False,
            max_new_tokens=224,
            subgoal_max_new_tokens=144,
        )
        arm_n_30 = prover_r3.prove_benchmark(
            bench30,
            n_model_rollouts=n_rollouts,
            repair_rounds=1,
            include_portfolio=False,
            max_new_tokens=224,
            subgoal_max_new_tokens=144,
        )
        saved_arms100["trained_star_r3_arm_n_neural_only"] = _strip_proofs(arm_n_100)
        saved_arms30["trained_star_r3_arm_n_neural_only"] = _strip_proofs(arm_n_30)
        _checkpoint_partial()
    n100_ids = set(arm_n_100["solved_theorem_ids"])  # type: ignore[arg-type]
    print(
        f"     `clean_star_r3.imf` Arm N: LB100 greedy={arm_n_100['neural_greedy_count']}, "
        f"pass@{n_rollouts}={arm_n_100[f'neural_pass_at_{n_rollouts}_count']}, "
        f"neural_closed_loop={arm_n_100['compiler_guided_closed_loop_count']} "
        f"(search={arm_n_100['neural_search_time_sec']}s, kernel={arm_n_100['lean_kernel_verify_time_sec']}s) | "
        f"LB30 Arm N={arm_n_30['compiler_guided_closed_loop_count']}",
        flush=True,
    )

    print("  -> [4/4] Evaluating `clean_star_r3.imf` Arm H (`include_portfolio=True`, Hybrid Neural + Portfolio)...", flush=True)
    arm_h_100 = prover_r3.prove_benchmark(
        bench100,
        n_model_rollouts=n_rollouts,
        repair_rounds=2,
        include_portfolio=True,
        max_new_tokens=224,
        subgoal_max_new_tokens=144,
    )
    arm_h_30 = prover_r3.prove_benchmark(
        bench30,
        n_model_rollouts=n_rollouts,
        repair_rounds=1,
        include_portfolio=True,
        max_new_tokens=224,
        subgoal_max_new_tokens=144,
    )
    h100_ids = set(arm_h_100["solved_theorem_ids"])  # type: ignore[arg-type]

    del m_r3
    gc.collect()
    torch.cuda.empty_cache()

    net_h_minus_p = sorted(h100_ids - p100_ids)
    net_n_minus_p = sorted(n100_ids - p100_ids)
    union_n_p = sorted(n100_ids | p100_ids)

    net_neural_proofs = {
        tid: arm_h_100["verified_proofs_by_id"][tid]  # type: ignore[index]
        for tid in net_h_minus_p
        if tid in arm_h_100.get("verified_proofs_by_id", {})  # type: ignore[operator]
    }

    attribution = {
        "arm_p_portfolio_only_count": len(p100_ids),
        "legacy_clean_sft_max88_greedy_count": 10,
        "legacy_clean_sft_max88_pass4_count": 11,
        "base_clean_sft_max224_arm_n_count": len(base_n_ids),
        "trained_star_r3_arm_n_neural_only_count": len(n100_ids),
        "trained_star_r3_arm_h_hybrid_count": len(h100_ids),
        "union_arm_n_and_arm_p_count": len(union_n_p),
        "arm_h_beats_arm_p": len(h100_ids) > len(p100_ids),
        "arm_h_minus_arm_p_delta": len(h100_ids) - len(p100_ids),
        "solved_by_arm_h_not_arm_p_ids": net_h_minus_p,
        "solved_by_arm_n_not_arm_p_ids": net_n_minus_p,
        "net_neural_verified_proofs_over_portfolio": net_neural_proofs,
    }
    print(
        f"\n[✓ Stage 1.3 Attribution Summary] Arm P={len(p100_ids)}/100 | "
        f"Base Arm N (max_new=224)={len(base_n_ids)}/100 | "
        f"Trained Arm N={len(n100_ids)}/100 | "
        f"Trained Arm H={len(h100_ids)}/100 (delta vs Arm P = +{len(h100_ids) - len(p100_ids)}, "
        f"net IDs={net_h_minus_p})",
        flush=True,
    )
    return {
        "router_gate_on_trained_star_r3": {
            "passed": rg_r3["passed"],
            "tok_embed_std": rg_r3["tok_embed_std"],
            "summary": rg_r3["summary"],
            "per_layer_active_experts": [int(l["active_experts"]) for l in rg_r3["layers"]],
        },
        "leanbench_100_attribution": attribution,
        "leanbench_100_arms": {
            "arm_p_portfolio_only": _strip_proofs(arm_p_100),
            "base_clean_sft_arm_n_max224": _strip_proofs(base_arm_n_100),
            "trained_star_r3_arm_n_neural_only": _strip_proofs(arm_n_100),
            "trained_star_r3_arm_h_hybrid": _strip_proofs(arm_h_100),
        },
        "leanbench_30_arms": {
            "arm_p_portfolio_only": _strip_proofs(arm_p_30),
            "trained_star_r3_arm_n_neural_only": _strip_proofs(arm_n_30),
            "trained_star_r3_arm_h_hybrid": _strip_proofs(arm_h_30),
        },
    }


def main() -> None:
    ap = argparse.ArgumentParser(description="Stage 1: Break 27/100 LeanBench-100 Ceiling with 3-Arm Attribution.")
    ap.add_argument("--steps", type=int, default=640)
    ap.add_argument("--rollouts", type=int, default=4)
    ap.add_argument("--force-retrain", action="store_true")
    ap.add_argument("--out", type=str, default=str(STAGE1_ABLATION_JSON))
    args = ap.parse_args()

    t0 = time.perf_counter()
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    tok = CodeBPETokenizer.load("checkpoints/hybrid_bpe_tokenizer_4k.json")
    full_tokens = build_full_untruncated_corpus(tok)
    _, val_tokens = _stratified_chunk_split(full_tokens, chunk_size=4096, val_every=20)
    spec_base = json.loads(
        Path("benchmark_results/spectral_baseline_clutch_768d_1280d.json").read_text(encoding="utf-8")
    )
    thresh_768 = spec_base["clutch_768d_381m"]["thresholds"]

    bench30 = json.loads(Path("benchmark_results/leanbench_30_holdout.json").read_text(encoding="utf-8"))
    bench100 = json.loads(Path("benchmark_results/leanbench_100_holdout.json").read_text(encoding="utf-8"))

    m_seed = IMFNextGenPolytopeLM.from_imf_checkpoint(str(CLEAN_SFT_BASE_IMF), device=device)
    lean_4fmt_enc, ds_audit = build_or_load_stage1_quarantined_4format_dataset(
        bench30=bench30,
        bench100=bench100,
        base_model=m_seed,
        tok=tok,
        device=device,
        seq_len=512,
    )
    del m_seed
    gc.collect()
    torch.cuda.empty_cache()

    ft_report = finetune_stage1_subgoal_rest_381m(
        tok=tok,
        val_tokens=val_tokens,
        thresh_768=thresh_768,
        lean_4fmt_enc=lean_4fmt_enc,
        bench30=bench30,
        bench100=bench100,
        device=device,
        steps=int(args.steps),
        batch_size=12,
        seq_len=512,
        force_retrain=bool(args.force_retrain),
    )

    out_p = Path(args.out)
    out_p.parent.mkdir(parents=True, exist_ok=True)

    eval_report = evaluate_three_arms_on_holdouts(
        tok=tok,
        bench30=bench30,
        bench100=bench100,
        device=device,
        n_rollouts=int(args.rollouts),
        partial_out_path=out_p,
        ds_audit=ds_audit,
        ft_report=ft_report,
        t0=t0,
    )
    full_out = {
        "dataset_quarantine_and_4format_audit": ds_audit,
        "stage1_finetune_clean_star_r3": ft_report,
        "three_arm_holdout_evaluation": eval_report,
        "total_elapsed_sec": round(time.perf_counter() - t0, 2),
    }
    out_p.write_text(json.dumps(full_out, indent=2) + "\n", encoding="utf-8")
    print(f"\n[STAGE 1 COMPLETE] Saved full 3-arm report to {out_p} in {full_out['total_elapsed_sec']}s", flush=True)


if __name__ == "__main__":
    main()
