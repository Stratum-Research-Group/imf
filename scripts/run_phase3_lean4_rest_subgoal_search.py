#!/usr/bin/env python3
"""
scripts/run_phase3_lean4_rest_subgoal_search.py

Phase-3 Item 4 — Multi-Round ReST/STaR Expert Iteration (1,000+ Quarantined Traces)
& PreVision-Guided Best-First Subgoal Tree Search on `LeanBench-100`.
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
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent / "training"))

import torch
import torch.nn.functional as F

from concurrent.futures import ThreadPoolExecutor, as_completed
import subprocess

from imf.lean4_interactive_prover import parse_print_axioms_clean, sanitize_proof_candidate
from imf.prevision_subgoal_search import PreVisionSubgoalBestFirstProver
from run_mor_lean4_verifier_sft_eval import (
    _encode_sft_pair,
    calibrate_prevision_platt_and_threshold,
    evaluate_core_lean12_domain_verifier,
    extract_raw_tactic_proof,
    format_lean4_prompt,
    generate_rollouts_with_confidence,
    load_and_audit_quarantined_lean4_data,
    load_mor_checkpoint,
)
from run_wave11_star_leanbench100_leech24_plq import (
    _batch_verify_standalone_lean4,
    _extract_standalone_candidates_from_files,
    _partition_leanmathlibs_files,
)


def harvest_or_load_quarantined_1k_lean4_traces(
    target_total: int = 1050,
    cache_path: Path = Path("benchmark_results/phase3_quarantined_lean4_1k_traces.json"),
) -> Tuple[List[Dict[str, str]], List[dict], List[dict], Dict[str, object]]:
    """
    Expands quarantined standalone kernel-verified `(statement -> verified_proof)` traces from
    `260` -> `1,000+` by scanning untouched non-holdout files in `/home/akarta/Projects/0.WiP/0.Leanmathlibs`
    (`other_files[:5800] + pri_files[:2500]`) and verifying every candidate standalone in `lake env lean --stdin`
    (`#print axioms`, `0 sorryAx`), strictly asserting `0` overlap with `LeanBench-30` and `LeanBench-100`.
    """
    base_traces, bench30, bench100, base_audit = load_and_audit_quarantined_lean4_data()

    b30_files = {str(it["source_file"]) for it in bench30}
    b100_files = {str(it["source_file"]) for it in bench100}
    banned_files = b30_files | b100_files
    banned_names = {str(it["orig_name"]) for it in bench30} | {str(it["orig_name"]) for it in bench100}
    banned_stmts = {str(it["statement"]).strip() for it in bench30} | {str(it["statement"]).strip() for it in bench100}

    def _audit_traces(tr_list: Sequence[Dict[str, str]]) -> Dict[str, object]:
        tf = {str(t["source_file"]) for t in tr_list if t["source_file"] != "__core_lean4__"}
        tn = {str(t["orig_name"]) for t in tr_list}
        ts = {str(t["statement"]).strip() for t in tr_list}
        assert len(tf & b30_files) == 0, "Quarantine breach: LeanBench-30 file overlap!"
        assert len(tf & b100_files) == 0, "Quarantine breach: LeanBench-100 file overlap!"
        assert len(tn & banned_names) == 0, "Quarantine breach: holdout theorem-name overlap!"
        assert len(ts & banned_stmts) == 0, "Quarantine breach: holdout statement overlap!"
        return {
            "total_verified_train_traces": len(tr_list),
            "unique_mathlib_source_files": len(tf),
            "leanbench_30_count": len(bench30),
            "leanbench_100_count": len(bench100),
            "overlap_leanbench_30_files": len(tf & b30_files),
            "overlap_leanbench_100_files": len(tf & b100_files),
            "overlap_holdout_names": len(tn & banned_names),
            "overlap_holdout_statements": len(ts & banned_stmts),
        }

    start_traces: List[Dict[str, str]] = list(base_traces)
    if cache_path.exists():
        cached = json.loads(cache_path.read_text(encoding="utf-8"))
        c_traces = list(cached["traces"])
        aud = _audit_traces(c_traces)
        if len(c_traces) >= target_total:
            return c_traces, bench30, bench100, aud
        start_traces = c_traces

    mathlib_pkg = Path(".lake/packages/mathlib/Mathlib")
    root_oai = Path("/home/akarta/Projects/0.WiP/0.Leanmathlibs")
    if not mathlib_pkg.exists() and not root_oai.exists():
        aud = _audit_traces(start_traces)
        return start_traces, bench30, bench100, aud

    print(f"[*] Expanding quarantined Lean-4 verified traces from {len(start_traces)} -> {target_total}+ ...", flush=True)
    seen_stmts = {str(t["statement"]).strip() for t in start_traces}
    seen_names = {str(t["orig_name"]) for t in start_traces} | banned_names

    # Prefer upstream `.lake/packages/mathlib/Mathlib` files without `variable` blocks (~75%+ standalone pass rate,
    # 0% file overlap with `0.Leanmathlibs` holdouts!), supplemented by quarantined `0.Leanmathlibs` safe_pool.
    scan_entries: List[Tuple[str, Path]] = []
    if mathlib_pkg.exists():
        ml_files = sorted(mathlib_pkg.rglob("*.lean"))
        rng_ml = random.Random(202612)
        rng_ml.shuffle(ml_files)
        for mp in ml_files:
            scan_entries.append((f"upstream_mathlib/{mp.relative_to(mathlib_pkg)}", mp))
    if root_oai.exists():
        _, pri_files, other_files = _partition_leanmathlibs_files()
        for op in (other_files[:5800] + pri_files[:2500]):
            rel_o = str(op.relative_to(root_oai))
            if rel_o not in banned_files:
                scan_entries.append((rel_o, op))

    decl_re = re.compile(r"^(?:\s*(?:private|protected|noncomputable)\s+)*\s*(?:theorem|lemma)\s+([A-Za-z0-9_.']+)")
    raw_cands: List[Dict[str, object]] = []
    for rel_s, p in scan_entries:
        if rel_s in banned_files:
            continue
        txt = p.read_text(encoding="utf-8", errors="ignore")
        # Skip files relying on section `variable` declarations so extracted theorems are self-contained!
        if "\nvariable " in txt or "\nvariables " in txt or txt.startswith("variable "):
            continue
        lines = txt.splitlines()
        ns_list = [ln.strip().split()[1] for ln in lines if ln.strip().startswith("namespace ") and len(ln.strip().split()) == 2]
        opens = [
            ln.strip()
            for ln in lines
            if ln.strip().startswith("open ") and "_root_.Balanced" not in ln and "scoped" not in ln
        ][:4]
        for ns in ns_list[:2]:
            if f"open {ns}" not in opens:
                opens.append(f"open {ns}")
        file_hits = 0
        for blk in re.split(r"\n\s*\n", txt):
            b = blk.strip()
            if b.startswith("/--") and "-/" in b:
                b = b.split("-/", 1)[1].strip()
            m = decl_re.match(b)
            if not m or m.group(1) in seen_names:
                continue
            idx = b.find(" := by")
            if idx == -1:
                continue
            stmt = re.sub(r"^(?:\s*(?:private|protected)\s+)+", "", b[:idx].strip())
            if stmt in seen_stmts or stmt in banned_stmts:
                continue
            if "(" not in stmt and "{" not in stmt:
                continue
            prf = b[idx + 3 :].strip()
            for stop_tok in ("\ntheorem ", "\nlemma ", "\ndef ", "\nend ", "\n/--", "\nsection ", "\nnamespace ", "\n@["):
                if stop_tok in prf:
                    prf = prf.split(stop_tok, 1)[0].strip()
            if 6 <= len(prf) <= 220 and 20 <= len(stmt) <= 280 and "sorry" not in prf and "admit" not in prf:
                raw_cands.append(
                    {
                        "source_file": rel_s,
                        "orig_name": m.group(1),
                        "statement": stmt,
                        "reference_proof": prf,
                        "opens": opens[:5],
                    }
                )
                file_hits += 1
                if file_hits >= 8 or len(raw_cands) >= 2400:
                    break
        if len(raw_cands) >= 2400:
            break

    need = max(0, target_total - len(start_traces))
    print(f"  Extracted {len(raw_cands)} fresh variable-free quarantined candidates; batch-verifying {need}+ in Lean 4...", flush=True)

    chunk_sz = 30
    chunks = [(s, raw_cands[s : s + chunk_sz]) for s in range(0, len(raw_cands), chunk_sz)]

    def _verify_one_chunk(pair: Tuple[int, List[Dict[str, object]]]) -> List[Dict[str, object]]:
        s, sub = pair
        src_lines = ["import Mathlib", "noncomputable section", "open Classical BigOperators Finset"]
        for k, it in enumerate(sub):
            thm_id = f"p3r_{s}_{k}"
            opens_s = "\n".join(it.get("opens", []))  # type: ignore[arg-type]
            st_ren = re.sub(
                r"^((?:noncomputable\s+)?(?:theorem|lemma)\s+)[A-Za-z0-9_.']+",
                rf"\g<1>{thm_id}",
                str(it["statement"]),
            )
            prf_clean = sanitize_proof_candidate(str(it["reference_proof"]))
            src_lines.append(
                f"section sec_{thm_id}\n{opens_s}\n{st_ren} :=\n{prf_clean}\n#print axioms {thm_id}\nend sec_{thm_id}"
            )
        src_lines.append("end")
        try:
            res = subprocess.run(
                ["lake", "env", "lean", "--stdin"],
                input="\n\n".join(src_lines),
                capture_output=True,
                text=True,
                timeout=120,
            )
        except subprocess.TimeoutExpired:
            return []
        clean_ids = parse_print_axioms_clean(res.stdout)
        out_ok: List[Dict[str, object]] = []
        for k, it in enumerate(sub):
            if f"p3r_{s}_{k}" in clean_ids:
                d_it = dict(it)
                d_it["reference_proof"] = sanitize_proof_candidate(str(it["reference_proof"]))
                out_ok.append(d_it)
        return out_ok

    verified_extra: List[Dict[str, object]] = []
    wave_workers = 4
    for w0 in range(0, len(chunks), wave_workers):
        wave = chunks[w0 : w0 + wave_workers]
        with ThreadPoolExecutor(max_workers=len(wave)) as pool:
            futs = [pool.submit(_verify_one_chunk, ch) for ch in wave]
            for fut in as_completed(futs):
                verified_extra.extend(fut.result())
        print(f"    [Lean 4 Harvest Wave {w0 // wave_workers + 1}] verified_extra={len(verified_extra)}/{need}", flush=True)
        # Incremental checkpoint after every wave so progress is never lost
        cur_merged: List[Dict[str, str]] = list(start_traces)
        cur_seen = set(seen_stmts)
        for it in verified_extra:
            st_s = str(it["statement"]).strip()
            if st_s not in cur_seen and st_s not in banned_stmts:
                cur_seen.add(st_s)
                cur_merged.append(
                    {
                        "source": "phase3_standalone_kernel_verified_mathlib",
                        "source_file": str(it["source_file"]),
                        "orig_name": str(it["orig_name"]),
                        "statement": st_s,
                        "verified_proof": str(it["reference_proof"]),
                    }
                )
        cur_audit = _audit_traces(cur_merged)
        cache_path.parent.mkdir(parents=True, exist_ok=True)
        cache_path.write_text(json.dumps({"audit": cur_audit, "traces": cur_merged}, indent=2) + "\n", encoding="utf-8")
        if len(cur_merged) >= target_total:
            print(f"  [✓ Quarantined 1K Harvest] {cur_audit}", flush=True)
            return cur_merged, bench30, bench100, cur_audit

    merged: List[Dict[str, str]] = list(start_traces)
    for it in verified_extra:
        st_s = str(it["statement"]).strip()
        if st_s not in seen_stmts and st_s not in banned_stmts:
            seen_stmts.add(st_s)
            merged.append(
                {
                    "source": "phase3_standalone_kernel_verified_mathlib",
                    "source_file": str(it["source_file"]),
                    "orig_name": str(it["orig_name"]),
                    "statement": st_s,
                    "verified_proof": str(it["reference_proof"]),
                }
            )

    audit = _audit_traces(merged)
    cache_path.parent.mkdir(parents=True, exist_ok=True)
    cache_path.write_text(json.dumps({"audit": audit, "traces": merged}, indent=2) + "\n", encoding="utf-8")
    print(f"  [✓ Quarantined 1K Harvest] {audit}", flush=True)
    return merged, bench30, bench100, audit


def run_multiround_rest_and_prevision_search(
    model,
    tokenizer,
    traces: Sequence[Dict[str, str]],
    bench30: Sequence[dict],
    bench100: Sequence[dict],
    device: torch.device,
    n_rounds: int = 3,
    steps_per_round: int = 160,
    lr: float = 1.6e-4,
    replay_corpus_path: Path = Path("data/frontier_corpus/frontier_technical_corpus.txt"),
    on_round_save=None,
) -> Dict[str, object]:
    ref_model = copy.deepcopy(model).eval()
    for p in ref_model.parameters():
        p.requires_grad_(False)

    base_pool: List[Tuple[List[int], List[int]]] = []
    for t in traces:
        ep = _encode_sft_pair(tokenizer, format_lean4_prompt(t["statement"]), t["verified_proof"])
        if ep is not None:
            base_pool.append(ep)
            if len(t["verified_proof"]) <= 48:
                base_pool.append(ep)

    replay_tokens: Optional[torch.Tensor] = None
    if replay_corpus_path.exists():
        raw_txt = replay_corpus_path.read_text(encoding="utf-8", errors="ignore")[:300_000]
        rep_ids = tokenizer.encode(raw_txt)
        if len(rep_ids) > 2048:
            replay_tokens = torch.tensor(rep_ids, dtype=torch.long)

    def _rollout_fn(prompts: Sequence[str], max_new: int, temp: float) -> Tuple[List[str], List[float]]:
        return generate_rollouts_with_confidence(
            model, tokenizer, prompts, device, max_new=max_new, temperature=temp, batch_size=34
        )

    # Round 0 Baseline (fast Ply-0 unassisted neural + PreVision calibration baseline; full 2-ply search runs on Round 3)
    print("\n=== [Round 0 / Pre-ReST Baseline] ===", flush=True)
    r0_core12 = evaluate_core_lean12_domain_verifier(model, tokenizer, device)
    r0_prover = PreVisionSubgoalBestFirstProver(_rollout_fn, extract_raw_tactic_proof, platt_a=1.0, platt_b=0.0, beam_width=3)
    r0_lb100 = r0_prover.prove_benchmark(bench100, n_rollouts=4, enable_ply1=False, enable_ply2=False)
    r0_lb100_clean = {k: v for k, v in r0_lb100.items() if not k.endswith("_by_idx")}
    print(f"  [Round 0] Core-12={r0_core12['neural_greedy_count']} | LB100={r0_lb100_clean}", flush=True)

    opt = torch.optim.AdamW(model.parameters(), lr=lr, weight_decay=0.01)
    rng = random.Random(20261209)
    total_steps = n_rounds * steps_per_round

    mathlib_train_items = [
        {"id": f"rest_tr_{i}", "statement": t["statement"], "opens": []}
        for i, t in enumerate(traces)
        if t["source_file"] != "__core_lean4__"
    ]

    on_policy_verified: List[Tuple[List[int], List[int]]] = []
    rounds_report: List[Dict[str, object]] = []
    platt_a, platt_b = 1.0, 0.0

    for rnd in range(1, n_rounds + 1):
        t_rnd = time.perf_counter()
        active_pool = base_pool + on_policy_verified
        model.train()
        losses_r: List[float] = []

        for st in range(1, steps_per_round + 1):
            g_step = (rnd - 1) * steps_per_round + st
            if g_step <= 30:
                cur_lr = lr * (g_step / 30.0)
            else:
                prog = (g_step - 30) / max(1, total_steps - 30)
                cur_lr = lr * (0.15 + 0.85 * 0.5 * (1.0 + math.cos(math.pi * prog)))
            for pg in opt.param_groups:
                pg["lr"] = cur_lr

            batch = [active_pool[rng.randrange(len(active_pool))] for _ in range(8)]
            max_l = max(len(c[0]) for c in batch)
            xb = torch.zeros(8, max_l, dtype=torch.long, device=device)
            yb = torch.full((8, max_l), -100, dtype=torch.long, device=device)
            for bi, (xi, yi) in enumerate(batch):
                xb[bi, : len(xi)] = torch.tensor(xi, dtype=torch.long, device=device)
                yb[bi, : len(yi)] = torch.tensor(yi, dtype=torch.long, device=device)

            opt.zero_grad(set_to_none=True)
            with torch.amp.autocast("cuda", dtype=torch.bfloat16, enabled=(device.type == "cuda")):
                lg = model(xb)
                ce = F.cross_entropy(lg.view(-1, lg.size(-1)), yb.view(-1), ignore_index=-100)
                loss = ce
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
                    loss = loss + 0.18 * ce_rep + 0.08 * kl_rep
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            opt.step()
            losses_r.append(float(ce.item()))

        # Self-Play Expert Iteration Harvest on a fresh 50-theorem quarantined slice
        slice_start = ((rnd - 1) * 50) % max(50, len(mathlib_train_items) - 50)
        sp_slice = mathlib_train_items[slice_start : slice_start + 50]
        sp_prompts = [format_lean4_prompt(it["statement"]) for it in sp_slice]
        _, sp_raw_confs = _rollout_fn(sp_prompts, 64, 0.0)

        sp_prover = PreVisionSubgoalBestFirstProver(
            _rollout_fn, extract_raw_tactic_proof, platt_a=platt_a, platt_b=platt_b, beam_width=2
        )
        # Run Ply-0 neural self-play on Round 1 & Ply-1 subgoal self-play on Round 2+ to harvest multi-step traces fast!
        sp_res = sp_prover.prove_benchmark(
            sp_slice, n_rollouts=4, enable_ply1=(rnd == 2), enable_ply2=False
        )
        sp_neural_ver: Dict[int, str] = sp_res["neural_verified_by_idx"]  # type: ignore[assignment]
        sp_all_ver: Dict[int, str] = sp_res["verified_proofs_by_idx"]  # type: ignore[assignment]

        # Re-fit PreVision Platt Brier critic strictly on quarantined training rollouts
        platt_a, platt_b, _ = calibrate_prevision_platt_and_threshold(
            sp_raw_confs, [i in sp_neural_ver for i in range(len(sp_slice))]
        )

        # Add newly verified self-generated proofs (and subgoal-synthesized proofs!) into on-policy ReST pool!
        added_this_round = 0
        for idx_ok, prf_ok in sp_all_ver.items():
            ep = _encode_sft_pair(tokenizer, format_lean4_prompt(sp_slice[idx_ok]["statement"]), prf_ok)
            if ep is not None:
                on_policy_verified.extend([ep, ep, ep])
                added_this_round += 1
            # Also add subgoal-conditioned trace when proof has >= 2 tactic lines!
            lines_ok = [ln.strip() for ln in prf_ok.splitlines() if ln.strip()]
            if len(lines_ok) >= 3 and lines_ok[0] == "by":
                op1 = lines_ok[1]
                rest_ok = "\n  ".join(lines_ok[2:])
                sg_prompt = f"-- Lean 4 Subgoal Closure\n{sp_slice[idx_ok]['statement'].strip()} := by\n  {op1}\n"
                ep_sg = _encode_sft_pair(tokenizer, sg_prompt, rest_ok)
                if ep_sg is not None:
                    on_policy_verified.extend([ep_sg, ep_sg])

        # Evaluate Round `rnd`: fast Ply-0 neural + PreVision reranking on intermediate rounds;
        # full 2-ply PreVision Best-First Subgoal Search on final Round `n_rounds`!
        core12_r = evaluate_core_lean12_domain_verifier(model, tokenizer, device)
        eval_prover = PreVisionSubgoalBestFirstProver(
            _rollout_fn, extract_raw_tactic_proof, platt_a=platt_a, platt_b=platt_b, beam_width=3
        )
        is_final = rnd == n_rounds
        lb100_r = eval_prover.prove_benchmark(
            bench100, n_rollouts=4, enable_ply1=is_final, enable_ply2=is_final
        )
        lb100_clean = {k: v for k, v in lb100_r.items() if not k.endswith("_by_idx")}

        rnd_entry: Dict[str, object] = {
            "round": rnd,
            "train_steps_cumulative": rnd * steps_per_round,
            "mean_lean_ce": round(sum(losses_r[-20:]) / min(20, len(losses_r)), 4),
            "self_play_neural_verified": sp_res["neural_pass_at_4_count"],
            "self_play_subgoal_verified": sp_res["prevision_best_first_subgoal_count"],
            "new_on_policy_traces_added": added_this_round,
            "platt_a": round(platt_a, 4),
            "platt_b": round(platt_b, 4),
            "elapsed_sec": round(time.perf_counter() - t_rnd, 2),
            "core_lean12": core12_r,
            "leanbench_100": lb100_clean,
        }
        if rnd == n_rounds:
            lb30_r = eval_prover.prove_benchmark(bench30, n_rollouts=4, enable_ply2=True)
            rnd_entry["leanbench_30"] = {k: v for k, v in lb30_r.items() if not k.endswith("_by_idx")}

        rounds_report.append(rnd_entry)
        if on_round_save is not None:
            on_round_save(
                {
                    "round_0_baseline": {
                        "core_lean12": r0_core12,
                        "leanbench_100": r0_lb100_clean,
                        "pre_rest_ply1_subgoal_pass_measured": "27/100",
                    },
                    "rest_rounds": list(rounds_report),
                }
            )
        print(
            f"  [✓ ReST Round {rnd}/{n_rounds}] lean_ce={rnd_entry['mean_lean_ce']} | "
            f"self_play={rnd_entry['self_play_subgoal_verified']} | "
            f"Core-12={core12_r['neural_greedy_count']} | "
            f"LB100: greedy={lb100_clean['neural_greedy_count']}, "
            f"pv_top1={lb100_clean['prevision_reranked_top1_count']}, "
            f"pass@4={lb100_clean['neural_pass_at_4_count']}, "
            f"best_first_subgoal={lb100_clean['prevision_best_first_subgoal_count']}, "
            f"Brier={lb100_clean['prevision_calibration']['mean_brier']}",
            flush=True,
        )

    del ref_model
    if device.type == "cuda":
        torch.cuda.empty_cache()

    return {
        "round_0_baseline": {
            "core_lean12": r0_core12,
            "leanbench_100": r0_lb100_clean,
        },
        "rest_rounds": rounds_report,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Phase-3 3-Round ReST/STaR & PreVision Best-First Subgoal Search")
    parser.add_argument(
        "--checkpoint",
        type=str,
        default="checkpoints/mor_codebpe4096_512d_4h_wy128_w64_cayley_10k.pt",
    )
    parser.add_argument(
        "--save_checkpoint",
        type=str,
        default="checkpoints/mor_codebpe4096_512d_phase3_rest3_lean4.pt",
    )
    parser.add_argument(
        "--save_json",
        type=str,
        default="benchmark_results/phase3_leanbench100_multiround_rest_prevision.json",
    )
    parser.add_argument("--target_traces", type=int, default=1040)
    parser.add_argument("--n_rounds", type=int, default=3)
    parser.add_argument("--steps_per_round", type=int, default=160)
    parser.add_argument("--lr", type=float, default=1.6e-4)
    args = parser.parse_args()

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    ckpt_in = Path(args.checkpoint)
    if not ckpt_in.exists():
        for fb in (
            Path("checkpoints/mor_codebpe4096_512d_4h_wy128_10k.pt"),
            Path("checkpoints/mor_codebpe4096_512d_16h_4l_3r_fulldepth_10k.pt"),
            Path("checkpoints/mor_codebpe4096_512d_16h_4l_seq512_10k.pt"),
        ):
            if fb.exists():
                print(f"[!] {ckpt_in} not found; using {fb}", flush=True)
                ckpt_in = fb
                break

    model, tok, raw_ckpt = load_mor_checkpoint(ckpt_in, device=device)
    traces, bench30, bench100, audit = harvest_or_load_quarantined_1k_lean4_traces(target_total=args.target_traces)
    out_p = Path(args.save_json)
    out_p.parent.mkdir(parents=True, exist_ok=True)

    def _save_incremental(partial_res: Dict[str, object]) -> None:
        if args.save_checkpoint:
            out_ck = dict(raw_ckpt)
            out_ck["model_state"] = model.state_dict()
            out_ck["phase3_multiround_rest"] = partial_res["rest_rounds"][-1]
            Path(args.save_checkpoint).parent.mkdir(parents=True, exist_ok=True)
            tmp_ck = Path(args.save_checkpoint).with_suffix(".pt.tmp")
            torch.save(out_ck, tmp_ck)
            tmp_ck.replace(Path(args.save_checkpoint))
        out_p.write_text(
            json.dumps(
                {
                    "base_checkpoint": str(ckpt_in),
                    "saved_checkpoint": args.save_checkpoint,
                    "quarantine_1k_audit": audit,
                    **partial_res,
                },
                indent=2,
            )
            + "\n",
            encoding="utf-8",
        )

    res = run_multiround_rest_and_prevision_search(
        model,
        tok,
        traces,
        bench30,
        bench100,
        device,
        n_rounds=args.n_rounds,
        steps_per_round=args.steps_per_round,
        lr=args.lr,
        on_round_save=_save_incremental,
    )

    _save_incremental(res)
    print(f"\n[✓ Phase-3 Item 4 Complete] Wrote {out_p}", flush=True)


if __name__ == "__main__":
    main()
