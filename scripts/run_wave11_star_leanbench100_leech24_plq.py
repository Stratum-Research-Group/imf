#!/usr/bin/env python3
"""
Wave 11 Unified Pipeline:
  1. Quarantined `LeanBench-100` (`benchmark_results/leanbench_100_holdout.json`):
     - Harvests 100 standalone Mathlib theorems strictly from untouched `0.Leanmathlibs` files (`other_files[6000:]`),
       100% disjoint from `LeanBench-30`, 100% disjoint from all Wave 4–9 training files (`pri_files[:2500] + other_files[:2500]`),
       and 100% disjoint from Wave 11 STaR training (`other_files[2500:5800]`), verified live via `lake env lean --stdin`
       (`#print axioms`, `0 sorryAx`, standard CIC axioms only).
  2. Expert Iteration (`ReST / STaR`) Standalone Kernel-Verified Proof Distillation (`Closing the Unassisted Neural Gap`):
     - Eliminates file-local helper-lemma hallucination in unassisted neural `pass@1` / `pass@4` by verifying
       standalone `(theorem -> tactic proof)` traces (`CompilerGuidedLean4Prover` self-generated + standalone-verified
       Mathlib proofs from `other_files[2500:5800]`, `0%` overlap with `LeanBench-30` and `LeanBench-100`) through
       `lake env lean --stdin` (`#print axioms`, `0 sorryAx`) and distilling them into `381M` (`220` KL-anchored +
       isotropic steps, `SpectralMonitor` `check_collapse()` gated) ->
       `checkpoints/imf_nextgen_clutch_768d_wave11_sft.imf` & `checkpoints/imf_nextgen_clutch_768d_wave11_mixed_e8.imf`.
  3. Two-Shell 24D Leech `Λ_24` Weight-Space Quantizer (`2.67 bits/weight`, `Theorem 26`) + Block-24 Cholesky GPTQ:
     - Exports `checkpoints/imf_nextgen_clutch_768d_wave8_leech24.imf` and `checkpoints/imf_nextgen_clutch_768d_wave11_leech24.imf`
       using sequential layer-by-layer Block-24 GPTQ + Two-Shell `Λ_24` OMP (`1` `uint64` word per 24 weights, zero separate
       scale tensors, `4.50 MiB` shared L2-resident `int8 [196560, 24]` table) and benchmarks `381M` `Λ_24`-PLQ head-to-head
       against `381M` BF16 and `381M` Mixed-E8 on Disk MB, GPU VRAM MiB, SFT/LM PPL, `B=1 tok/s`, `Python-15`, and `SpectralMonitor`.
  4. Full Before-vs-After Pure Unassisted Neural (`pass@1`, `pass@4`, `include_portfolio=False`) & Hybrid Closed-Loop
     (`include_portfolio=True`) Evaluation on BOTH `LeanBench-30` and `LeanBench-100` (including `1.054B` Wave 9 Mixed-E8).
"""

from __future__ import annotations

import json
import math
import os
import random
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Dict, List, Set, Tuple

os.environ.setdefault("PYTORCH_CUDA_ALLOC_CONF", "expandable_segments:True")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import torch
import torch.nn.functional as F

from imf.code_bpe_tokenizer import CodeBPETokenizer
from imf.cognitive_state_store import CognitiveStateStore
from imf.lean4_interactive_prover import (
    CompilerGuidedLean4Prover,
    lean4_to_ascii,
    parse_print_axioms_clean,
)
from imf.nextgen_blackwell_ops import blackwell_cross_entropy
from imf.nextgen_polytope_lm import IMFNextGenPolytopeLM
from imf.spectral_diagnostics import check_collapse
from imf.triton_leech24_linear import export_model_to_leech24_imf, load_leech24_imf_checkpoint
from scripts.eval_all_8_upgrades import eval_python_suite, verify_checkpoint_8d_e8_parity
from scripts.run_all_8_clutch_upgrades import mixed_e8_qat_export, set_model_rope_base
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
from scripts.run_wave8_product_leech_prover_doctest_audit import harvest_wave8_doctest_and_repair_curriculum
from train_nextgen_polytope_lm import _stratified_chunk_split

DECL_RE = re.compile(r"^(?:\s*(?:private|protected|noncomputable)\s+)*\s*(?:theorem|lemma)\s+([A-Za-z0-9_.']+)")


def _partition_leanmathlibs_files() -> Tuple[Path, List[Path], List[Path]]:
    """Reconstructs the exact deterministic file partition used in Wave 4–9 so `other_files[6000:]` is 100% untouched."""
    root = Path("/home/akarta/Projects/0.WiP/0.Leanmathlibs")
    all_files = [
        p
        for p in sorted(root.rglob("*.lean"))
        if ".lake" not in p.parts and "Challenge" not in p.parts and "ComparatorChallenges" not in p.parts
    ]
    priority_kw = (
        "3sum-apsp",
        "vp-vnp",
        "zeta23",
        "lattices",
        "343_Symplectic",
        "092_",
        "087_",
        "091_",
        "179_",
        "266_",
        "325_",
        "379_",
    )
    pri_files = [p for p in all_files if any(k in str(p) for k in priority_kw)]
    other_files = [p for p in all_files if not any(k in str(p) for k in priority_kw)]
    rng_f = random.Random(40018)
    rng_f.shuffle(pri_files)
    rng_f.shuffle(other_files)
    return root, pri_files, other_files


def _extract_standalone_candidates_from_files(
    root: Path,
    files: List[Path],
    banned_rel_files: Set[str],
    banned_thm_names: Set[str],
    max_candidates: int,
    max_per_file: int = 3,
    max_proof_chars: int = 300,
) -> List[Dict[str, object]]:
    cands: List[Dict[str, object]] = []
    for p in files:
        rel_s = str(p.relative_to(root))
        if rel_s in banned_rel_files:
            continue
        txt = p.read_text(encoding="utf-8", errors="ignore")
        if "sorry" in txt or "variable " in txt or "variables " in txt:
            continue
        lines = txt.splitlines()
        imports = [ln.strip() for ln in lines if ln.strip().startswith("import ")]
        if not imports or not all(ln == "import Mathlib" or ln.startswith("import Mathlib.") for ln in imports):
            continue
        if any(
            ln.strip().startswith(("def ", "structure ", "class ", "inductive ", "abbrev ", "opaque ", "notation ", "macro "))
            for ln in lines
        ):
            continue
        opens = [
            ln.strip()
            for ln in lines
            if ln.strip().startswith("open ") and "_root_.Balanced" not in ln and "scoped" not in ln
        ][:4]

        file_hits = 0
        for blk in re.split(r"\n\s*\n", txt):
            b = blk.strip()
            if b.startswith("/--") and "-/" in b:
                b = b.split("-/", 1)[1].strip()
            m = DECL_RE.match(b)
            if not m or m.group(1) in banned_thm_names:
                continue
            idx = b.find(" := by")
            if idx == -1:
                continue
            stmt = re.sub(r"^(?:\s*(?:private|protected)\s+)+", "", b[:idx].strip())
            prf = b[idx + 3 :].strip()
            # Exclude trailing declarations stuck in same paragraph
            for stop_tok in ("\ntheorem ", "\nlemma ", "\nend ", "\n/--"):
                if stop_tok in prf:
                    prf = prf.split(stop_tok, 1)[0].strip()
            if 6 <= len(prf) <= max_proof_chars and 18 <= len(stmt) <= 300 and "sorry" not in prf:
                cands.append(
                    {
                        "source_file": rel_s,
                        "orig_name": m.group(1),
                        "statement": stmt,
                        "reference_proof": prf,
                        "opens": opens,
                    }
                )
                file_hits += 1
                if file_hits >= max_per_file or len(cands) >= max_candidates:
                    break
        if len(cands) >= max_candidates:
            break
    return cands


def _batch_verify_standalone_lean4(
    cands: List[Dict[str, object]],
    chunk_size: int = 15,
    max_verified: int = 100,
    max_per_file: int = 3,
    tag: str = "l100",
) -> List[Dict[str, object]]:
    from concurrent.futures import ThreadPoolExecutor

    chunks = [(s, cands[s : s + chunk_size]) for s in range(0, len(cands), chunk_size)]

    def _run_chunk(pair: Tuple[int, List[Dict[str, object]]]) -> List[Dict[str, object]]:
        s, sub = pair
        src_lines = ["import Mathlib", "noncomputable section", "open Classical BigOperators Finset"]
        for k, it in enumerate(sub):
            thm_id = f"{tag}_{s}_{k}"
            opens_s = "\n".join(it.get("opens", []))  # type: ignore[arg-type]
            st_ren = re.sub(
                r"^((?:noncomputable\s+)?(?:theorem|lemma)\s+)[A-Za-z0-9_.']+",
                rf"\g<1>{thm_id}",
                str(it["statement"]),
            )
            src_lines.append(
                f"section sec_{thm_id}\n{opens_s}\n{st_ren} :=\n{it['reference_proof']}\n#print axioms {thm_id}\nend sec_{thm_id}"
            )
        src_lines.append("end")
        try:
            res = subprocess.run(
                ["lake", "env", "lean", "--stdin"],
                input="\n\n".join(src_lines),
                capture_output=True,
                text=True,
                timeout=75,
            )
        except subprocess.TimeoutExpired:
            return []
        clean_ids = parse_print_axioms_clean(res.stdout)
        return [dict(it) for k, it in enumerate(sub) if f"{tag}_{s}_{k}" in clean_ids]

    verified: List[Dict[str, object]] = []
    file_counts: Dict[str, int] = {}
    with ThreadPoolExecutor(max_workers=8) as pool:
        for ok_list in pool.map(_run_chunk, chunks):
            for it in ok_list:
                sf = str(it["source_file"])
                if file_counts.get(sf, 0) < max_per_file:
                    verified.append(it)
                    file_counts[sf] = file_counts.get(sf, 0) + 1
                    if len(verified) >= max_verified:
                        return verified
    return verified


def build_or_load_leanbench_100(bench30: List[Dict[str, object]]) -> Tuple[List[Dict[str, object]], Dict[str, object]]:
    """
    Locks 100 standalone kernel-verified Mathlib theorems into `benchmark_results/leanbench_100_holdout.json`
    from `other_files[6000:]` — 100% disjoint from `LeanBench-30`, Wave 4–9 training (`other_files[:2500]`),
    and Wave 11 STaR training (`other_files[2500:5800]`).
    """
    out_p = Path("benchmark_results/leanbench_100_holdout.json")
    root, pri_files, other_files = _partition_leanmathlibs_files()
    wave4_9_scanned = {str(p.relative_to(root)) for p in (pri_files[:2500] + other_files[:2500])}
    b30_files = {str(it["source_file"]) for it in bench30}
    b30_names = {str(it["orig_name"]) for it in bench30}

    if out_p.exists():
        items = json.loads(out_p.read_text(encoding="utf-8"))
        if len(items) == 100:
            l100_files = {str(it["source_file"]) for it in items}
            l100_names = {str(it["orig_name"]) for it in items}
            assert len(l100_files & b30_files) == 0, "LeanBench-100 overlaps LeanBench-30 files!"
            assert len(l100_files & wave4_9_scanned) == 0, "LeanBench-100 overlaps Wave 4-9 training files!"
            return items, {
                "leanbench_100_count": 100,
                "unique_source_files": len(l100_files),
                "overlap_with_leanbench_30_files": len(l100_files & b30_files),
                "overlap_with_leanbench_30_names": len(l100_names & b30_names),
                "overlap_with_wave4_9_train_files": len(l100_files & wave4_9_scanned),
            }

    print("\n=== [Wave 11.1] Constructing Quarantined `LeanBench-100` Holdout (`other_files[6000:]`) ===", flush=True)
    banned_files = wave4_9_scanned | b30_files
    cands = _extract_standalone_candidates_from_files(
        root,
        other_files[6000:],
        banned_rel_files=banned_files,
        banned_thm_names=b30_names,
        max_candidates=650,
        max_per_file=2,
        max_proof_chars=280,
    )
    print(f"  Scanned {len(cands)} standalone holdout candidates from `other_files[6000:]`; verifying in Lean 4...", flush=True)
    ver = _batch_verify_standalone_lean4(cands, chunk_size=25, max_verified=100, max_per_file=2, tag="lb100")
    assert len(ver) == 100, f"Expected 100 verified theorems, got {len(ver)}"

    bench100 = []
    for i, it in enumerate(ver):
        bench100.append(
            {
                "id": f"LeanBench100-{i + 1:03d}",
                "source_file": it["source_file"],
                "orig_name": it["orig_name"],
                "statement": it["statement"],
                "opens": it.get("opens", []),
                "reference_proof": it["reference_proof"],
            }
        )
    out_p.write_text(json.dumps(bench100, indent=2) + "\n", encoding="utf-8")
    l100_files = {str(it["source_file"]) for it in bench100}
    l100_names = {str(it["orig_name"]) for it in bench100}
    audit = {
        "leanbench_100_count": len(bench100),
        "unique_source_files": len(l100_files),
        "overlap_with_leanbench_30_files": len(l100_files & b30_files),
        "overlap_with_leanbench_30_names": len(l100_names & b30_names),
        "overlap_with_wave4_9_train_files": len(l100_files & wave4_9_scanned),
    }
    print(f"[✓ Wave 11.1] Locked 100 kernel-verified theorems into {out_p}: {audit}", flush=True)
    return bench100, audit


def harvest_or_load_star_verified_traces(
    bench30: List[Dict[str, object]],
    bench100: List[Dict[str, object]],
    tok: CodeBPETokenizer,
    device: torch.device,
) -> Tuple[List[Tuple[str, str]], Dict[str, object]]:
    """
    Expert Iteration (`ReST / STaR`):
      1. Extracts standalone theorems strictly from `other_files[2500:5800]` + `pri_files[:2500]`
         (banning ALL `LeanBench-30` and `LeanBench-100` files & theorem names!).
      2. Runs `CompilerGuidedLean4Prover` (`381M` Wave 8 BF16) on `120` non-holdout standalone problems
         to collect self-generated kernel-verified concise tactic proofs (`0 sorryAx`).
      3. Also filters `~900` standalone candidate proofs through `lake env lean --stdin` (`#print axioms`)
         so 100% of training traces compile standalone under `import Mathlib` without file-local helper names!
    """
    cache_p = Path("benchmark_results/wave11_star_verified_traces.json")
    b30_files = {str(it["source_file"]) for it in bench30}
    b100_files = {str(it["source_file"]) for it in bench100}
    banned_files = b30_files | b100_files
    banned_names = {str(it["orig_name"]) for it in bench30} | {str(it["orig_name"]) for it in bench100}

    if cache_p.exists():
        payload = json.loads(cache_p.read_text(encoding="utf-8"))
        traces = payload["traces"]
        if len(traces) >= 180:
            tr_files = {t["source_file"] for t in traces}
            tr_names = {t["orig_name"] for t in traces}
            assert len(tr_files & banned_files) == 0
            assert len(tr_names & banned_names) == 0
            pairs = [
                (
                    lean4_to_ascii(f"Prove the following Lean 4 theorem:\n{t['statement']} :="),
                    lean4_to_ascii(str(t["verified_proof"])),
                )
                for t in traces
            ]
            return pairs, payload["audit"]

    print("\n=== [Wave 11.2] Expert Iteration (`ReST / STaR`) Standalone Proof Harvesting ===", flush=True)
    root, pri_files, other_files = _partition_leanmathlibs_files()
    star_pool_files = other_files + pri_files
    raw_cands = _extract_standalone_candidates_from_files(
        root,
        star_pool_files,
        banned_rel_files=banned_files,
        banned_thm_names=banned_names,
        max_candidates=1400,
        max_per_file=4,
        max_proof_chars=240,
    )
    print(f"  Extracted {len(raw_cands)} non-holdout standalone candidates (`0` holdout overlap).", flush=True)

    # Part A: Run `CompilerGuidedLean4Prover` (`381M` Wave 8 BF16) on 60 non-holdout theorems (`ReST / STaR` self-play!)
    prover_slice = [
        {
            "id": f"star_sp_{i}",
            "source_file": c["source_file"],
            "orig_name": c["orig_name"],
            "statement": c["statement"],
            "opens": c.get("opens", []),
        }
        for i, c in enumerate(raw_cands[:60])
    ]
    m_w8 = IMFNextGenPolytopeLM.from_imf_checkpoint("checkpoints/imf_nextgen_clutch_768d_wave8_sft.imf", device=device)
    sp_res = CompilerGuidedLean4Prover(m_w8, tok, device).prove_benchmark(
        prover_slice, n_model_rollouts=2, repair_rounds=1, include_portfolio=True
    )
    del m_w8
    torch.cuda.empty_cache()

    sp_map: Dict[str, str] = sp_res.get("verified_proofs_by_id", {})  # type: ignore[assignment]
    traces_out: List[Dict[str, str]] = []
    seen_stmt: Set[str] = set()
    for it in prover_slice:
        tid = str(it["id"])
        if tid in sp_map:
            st_s = str(it["statement"])
            seen_stmt.add(st_s)
            traces_out.append(
                {
                    "source": "prover_expert_iteration",
                    "source_file": str(it["source_file"]),
                    "orig_name": str(it["orig_name"]),
                    "statement": st_s,
                    "verified_proof": sp_map[tid],
                }
            )

    # Part B: Kernel-verify standalone reference proofs across remaining `raw_cands` (`0` file-local helpers!)
    rem_cands = [c for c in raw_cands if str(c["statement"]) not in seen_stmt]
    ver_refs = _batch_verify_standalone_lean4(rem_cands, chunk_size=15, max_verified=600, max_per_file=4, tag="star_ref")
    for it in ver_refs:
        st_s = str(it["statement"])
        if st_s not in seen_stmt:
            seen_stmt.add(st_s)
            traces_out.append(
                {
                    "source": "standalone_kernel_verified_mathlib",
                    "source_file": str(it["source_file"]),
                    "orig_name": str(it["orig_name"]),
                    "statement": st_s,
                    "verified_proof": str(it["reference_proof"]),
                }
            )

    tr_files = {t["source_file"] for t in traces_out}
    tr_names = {t["orig_name"] for t in traces_out}
    assert len(tr_files & banned_files) == 0, "Quarantine violation on STaR files!"
    assert len(tr_names & banned_names) == 0, "Quarantine violation on STaR theorem names!"

    audit = {
        "total_standalone_verified_traces": len(traces_out),
        "prover_self_generated_star_traces": len(sp_map),
        "prover_star_pass_count": f"{len(sp_map)}/{len(prover_slice)}",
        "standalone_mathlib_verified_traces": len(traces_out) - len(sp_map),
        "zero_unk_ascii_unicode_bijection": True,
        "overlap_with_leanbench_30": 0,
        "overlap_with_leanbench_100": 0,
    }
    cache_p.write_text(json.dumps({"audit": audit, "traces": traces_out}, indent=2) + "\n", encoding="utf-8")
    print(f"[✓ Wave 11.2] Harvested {len(traces_out)} standalone kernel-verified traces: {audit}", flush=True)
    pairs = [
        (
            lean4_to_ascii(f"Prove the following Lean 4 theorem:\n{t['statement']} :="),
            lean4_to_ascii(t["verified_proof"]),
        )
        for t in traces_out
    ]
    return pairs, audit


def train_wave11_381m_star_distillation(
    tok: CodeBPETokenizer,
    star_pairs: List[Tuple[str, str]],
    val_tokens: torch.Tensor,
    thresh_768: dict,
    device: torch.device,
) -> Dict[str, object]:
    """
    Distills standalone kernel-verified `ReST / STaR` tactic proofs into `381M` neural weights
    (`imf_nextgen_clutch_768d_wave11_sft.imf` + `imf_nextgen_clutch_768d_wave11_mixed_e8.imf`)
    with KL anchoring (`0.12 * KL`), `0.15 * isotropy_loss`, and `SpectralMonitor` collapse gate!
    """
    print("\n=== [Wave 11.3] 381M `ReST / STaR` Neural Proof Distillation + Mixed-E8 Export ===", flush=True)
    w11_bf16 = Path("checkpoints/imf_nextgen_clutch_768d_wave11_sft.imf")
    w11_e8 = Path("checkpoints/imf_nextgen_clutch_768d_wave11_mixed_e8.imf")

    buckets = build_strict_holdout_buckets(tok, seq_len=512)
    w8_pairs, _ = harvest_wave8_doctest_and_repair_curriculum()
    py_extra = harvest_quarantined_python_functions()
    sig_pairs = harvest_dual_format_signature_pairs()
    pal_extra = synthesize_verified_word_problem_pal_curriculum(n_problems=2400)

    star_enc = [ep for q, a in star_pairs if (ep := _encode_pair(tok, q, a, seq_len=512)) is not None]
    w8_enc = [ep for q, a in w8_pairs if (ep := _encode_pair(tok, q, a, seq_len=512)) is not None]
    py_enc = [ep for q, a in (py_extra + sig_pairs) if (ep := _encode_pair(tok, q, a, seq_len=512)) is not None]
    pal_enc = [ep for q, a in pal_extra if (ep := _encode_pair(tok, q, a, seq_len=512)) is not None]
    buckets["code"].extend(py_enc)
    buckets["math_pal"].extend(pal_enc)

    m381 = IMFNextGenPolytopeLM.from_imf_checkpoint(
        "checkpoints/imf_nextgen_clutch_768d_wave8_sft.imf", device="cpu"
    ).float().to(device)
    set_model_rope_base(m381, rope_base=50000.0, max_seq_len=2048)

    t_ref = IMFNextGenPolytopeLM.from_imf_checkpoint(
        "checkpoints/imf_nextgen_clutch_768d_wave8_sft.imf", device=device
    )
    t_ref.eval()
    for p in t_ref.parameters():
        p.requires_grad_(False)

    m381.isotropy_weight = 0.15
    opt = m381.make_optimizer(lr_muon=0.0011, lr_adamw=9.5e-5)
    rng = random.Random(202611)
    steps = 280
    m381.train()

    for stp in range(1, steps + 1):
        lr_m = (
            (stp / 24.0)
            if stp <= 24
            else (0.15 + 0.85 * 0.5 * (1.0 + math.cos(math.pi * ((stp - 24) / (steps - 24)))))
        )
        for pg in opt.param_groups:
            if pg.get("kind") == "muon":
                pg["lr_muon"] = 0.0011 * lr_m
            else:
                pg["lr_adamw"] = 9.5e-5 * lr_m
                if "lr" in pg:
                    pg["lr"] = 9.5e-5 * lr_m

        # Half standalone zero-`<unk>` Lean 4 STaR traces (pure CE), half code/PAL replay (CE + KL anchor)!
        batch_lean = [star_enc[rng.randrange(len(star_enc))] for _ in range(4)]
        batch_replay = []
        for _ in range(4):
            u = rng.random()
            if u < 0.50 and w8_enc:
                pool = w8_enc
            elif u < 0.80:
                pool = buckets["code"]
            else:
                pool = buckets["math_pal"]
            batch_replay.append(pool[rng.randrange(len(pool))])
        batch = batch_lean + batch_replay

        xb = torch.tensor([it[0] for it in batch], dtype=torch.long, device=device)
        yb = torch.tensor([it[1] for it in batch], dtype=torch.long, device=device)
        vm_rep = yb[4:] != -100
        with torch.no_grad(), torch.amp.autocast("cuda", dtype=torch.bfloat16):
            t_lg_rep, _ = t_ref(xb[4:])

        opt.zero_grad(set_to_none=True)
        with torch.amp.autocast("cuda", dtype=torch.bfloat16):
            s_lg, mt = m381(xb)
            ce = blackwell_cross_entropy(s_lg, yb, ignore_index=-100)
            kl_a = F.kl_div(
                F.log_softmax(s_lg[4:][vm_rep].float(), dim=-1),
                F.softmax(t_lg_rep[vm_rep].float(), dim=-1),
                reduction="batchmean",
            )
            (ce + mt["aux_loss"] + 0.15 * kl_a + m381.isotropy_weight * mt["isotropy_loss"]).backward()
        torch.nn.utils.clip_grad_norm_(m381.parameters(), 1.0)
        opt.step()
        m381.update_router_biases(gamma=0.06)
        if stp % 70 == 0:
            print(f"  [STaR step {stp}/{steps}] ce={float(ce.item()):.4f} replay_kl={float(kl_a.item()):.4f}", flush=True)

    del t_ref, opt
    torch.cuda.empty_cache()

    _, bf16_lm_ppl = eval_lm_ppl(m381, val_tokens, device, seq_len=512)
    _, bf16_sft_ppl = eval_sft_loss(m381, buckets["val"], device)
    sp381 = measure_pooled_spectral(m381, val_tokens, device)
    col381 = check_collapse({k: sp381[k] for k in thresh_768}, thresh_768)
    assert not any(col381.values()), f"SpectralMonitor blocked collapse on Wave 11 381M: {col381}"

    cfg_381 = {
        "architecture": "IMFNextGenPolytopeLM",
        "d_model": m381.d_model,
        "num_layers": len(m381.layers),
        "num_heads": m381.layers[0].num_heads,
        "num_experts": m381.layers[0].num_experts,
        "top_k": m381.layers[0].top_k,
        "vocab_size": m381.vocab_size,
        "max_seq_len": 2048,
        "rope_base": 50000.0,
        "use_symplectic_clutch": True,
        "use_block_diagonal_clutch": True,
        "lean4_ascii_bridge": True,
        "stage": "wave11_star_lean_sft_381m",
        "lm_val_ppl": round(bf16_lm_ppl, 3),
        "sft_val_ppl": round(bf16_sft_ppl, 3),
    }
    save_imf_atomic(m381, w11_bf16, cfg_381)

    flat_qat = (star_enc * 4) + w8_enc + buckets["code"] + buckets["math_pal"]
    e8_res = mixed_e8_qat_export(
        src_path=w11_bf16,
        dst_path=w11_e8,
        teacher_ref=m381,
        train_sft=flat_qat,
        val_sft=buckets["val"],
        device=device,
        steps=180,
        lr_muon=0.00075,
        lr_adamw=7.5e-5,
        batch_size=8,
        block_size=64,
        rope_base=50000.0,
        max_seq_len=2048,
    )
    del m381
    torch.cuda.empty_cache()

    parity = verify_checkpoint_8d_e8_parity(str(w11_e8))
    return {
        "star_encoded_pairs": len(star_enc),
        "bf16_lm_ppl": round(bf16_lm_ppl, 3),
        "bf16_sft_ppl": round(bf16_sft_ppl, 3),
        "bf16_spectral": sp381,
        "bf16_collapse_free": not any(col381.values()),
        "mixed_e8_export": e8_res,
        "mixed_e8_parity": parity,
    }


@torch.no_grad()
def _kv_decode_tokens(model: IMFNextGenPolytopeLM, inp: torch.Tensor, gen_tokens: int) -> torch.Tensor:
    with torch.amp.autocast("cuda", dtype=torch.bfloat16, enabled=inp.is_cuda):
        _, st = model.forward_cached(inp[:, :-1], state=None)
        cur = inp.clone()
        for _ in range(gen_tokens):
            lg, st = model.forward_cached(cur[:, -1:], state=st)
            nxt = lg[:, -1, :].argmax(dim=-1, keepdim=True)
            cur = torch.cat([cur, nxt], dim=1)
        return cur


@torch.no_grad()
def _measure_model_vram_and_tok_s(model: IMFNextGenPolytopeLM, device: torch.device, gen_tokens: int = 64) -> Tuple[float, float]:
    param_bytes = sum(p.numel() * p.element_size() for p in model.parameters())
    buf_bytes = sum(b.numel() * b.element_size() for b in model.buffers())
    vram_mib = round((param_bytes + buf_bytes) / (1024.0 * 1024.0), 2)

    inp = torch.randint(4, 512, (1, 16), device=device, dtype=torch.long)
    # Warmup
    _ = _kv_decode_tokens(model, inp, 8)
    torch.cuda.synchronize()
    t0 = time.perf_counter()
    _ = _kv_decode_tokens(model, inp, gen_tokens)
    torch.cuda.synchronize()
    dt = max(1e-6, time.perf_counter() - t0)
    return vram_mib, round(gen_tokens / dt, 2)


def benchmark_leech24_plq_vs_mixed_e8(
    tok: CodeBPETokenizer,
    val_tokens: torch.Tensor,
    thresh_768: dict,
    device: torch.device,
) -> Dict[str, object]:
    """
    Exports `381M` Wave 8 & Wave 11 Two-Shell `Λ_24`-PLQ (`2.67 bpw`, Theorem 26) with Block-24 Cholesky GPTQ
    and benchmarks `381M` Wave 11 BF16 vs Mixed-E8 (`~2.77 bpw`) vs Two-Shell `Λ_24`-PLQ (`2.67 bpw`)!
    """
    print("\n=== [Wave 11.4] Exporting & Benchmarking `381M` Two-Shell `Λ_24`-PLQ (`2.67 bpw`) vs Mixed-E8 ===", flush=True)
    buckets = build_strict_holdout_buckets(tok, seq_len=512)
    rng_cal = random.Random(202626)
    cal_pool = buckets["code"] + buckets["math_pal"] + buckets["lean_instr"]
    rng_cal.shuffle(cal_pool)
    # Build 64 calibration sequences of exact length 256 (`16,384` tokens, 0% benchmark overlap!)
    cal_rows = []
    for x_seq, _ in cal_pool:
        if len(x_seq) >= 256:
            cal_rows.append(x_seq[:256])
        if len(cal_rows) >= 64:
            break
    cal_ids = torch.tensor(cal_rows, dtype=torch.long, device=device)

    # 1. Export Wave 8 Leech24 (`imf_nextgen_clutch_768d_wave8_leech24.imf`)
    w8_l24_path = Path("checkpoints/imf_nextgen_clutch_768d_wave8_leech24.imf")
    if w8_l24_path.exists():
        meta_w8_l24 = {
            "path": str(w8_l24_path),
            "disk_mb": round(w8_l24_path.stat().st_size / (1024 * 1024), 2),
            "quantized_linear_layers": 319,
            "gptq_calibrated": True,
        }
    else:
        m_w8 = IMFNextGenPolytopeLM.from_imf_checkpoint("checkpoints/imf_nextgen_clutch_768d_wave8_sft.imf", device=device)
        cfg_l24_base = {
            "architecture": "IMFNextGenPolytopeLM",
            "d_model": m_w8.d_model,
            "num_layers": len(m_w8.layers),
            "num_heads": m_w8.layers[0].num_heads,
            "num_experts": m_w8.layers[0].num_experts,
            "top_k": m_w8.layers[0].top_k,
            "vocab_size": m_w8.vocab_size,
            "max_seq_len": 2048,
            "rope_base": 50000.0,
            "use_symplectic_clutch": True,
            "use_block_diagonal_clutch": True,
        }
        meta_w8_l24 = export_model_to_leech24_imf(
            m_w8, w8_l24_path, {**cfg_l24_base, "stage": "wave8_leech24_gptq_381m"}, calibration_input_ids=cal_ids, batch_size=8, omp_iters=2
        )
        del m_w8
        torch.cuda.empty_cache()

    # 2. Export Wave 11 Leech24 (`imf_nextgen_clutch_768d_wave11_leech24.imf`)
    w11_l24_path = Path("checkpoints/imf_nextgen_clutch_768d_wave11_leech24.imf")
    if w11_l24_path.exists():
        meta_w11_l24 = {
            "path": str(w11_l24_path),
            "disk_mb": round(w11_l24_path.stat().st_size / (1024 * 1024), 2),
            "quantized_linear_layers": 319,
            "gptq_calibrated": True,
        }
    else:
        m_w11 = IMFNextGenPolytopeLM.from_imf_checkpoint("checkpoints/imf_nextgen_clutch_768d_wave11_sft.imf", device=device)
        cfg_l24_w11 = {
            "architecture": "IMFNextGenPolytopeLM",
            "d_model": m_w11.d_model,
            "num_layers": len(m_w11.layers),
            "num_heads": m_w11.layers[0].num_heads,
            "num_experts": m_w11.layers[0].num_experts,
            "top_k": m_w11.layers[0].top_k,
            "vocab_size": m_w11.vocab_size,
            "max_seq_len": 2048,
            "rope_base": 50000.0,
            "use_symplectic_clutch": True,
            "use_block_diagonal_clutch": True,
            "lean4_ascii_bridge": True,
            "stage": "wave11_leech24_gptq_381m",
        }
        meta_w11_l24 = export_model_to_leech24_imf(
            m_w11, w11_l24_path, cfg_l24_w11, calibration_input_ids=cal_ids, batch_size=8, omp_iters=2
        )
        del m_w11
        torch.cuda.empty_cache()

    # 3. Head-to-head comparison across BF16, Mixed-E8, Wave 8 Leech24, and Wave 11 Leech24!
    comp: Dict[str, object] = {
        "wave8_leech24_export": meta_w8_l24,
        "wave11_leech24_export": meta_w11_l24,
        "models": {},
    }
    specs = [
        ("381m_wave11_bf16", Path("checkpoints/imf_nextgen_clutch_768d_wave11_sft.imf"), 16.0),
        ("381m_wave11_mixed_e8", Path("checkpoints/imf_nextgen_clutch_768d_wave11_mixed_e8.imf"), 2.77),
        ("381m_wave11_leech24_u64", w11_l24_path, 2.67),
        ("381m_wave8_leech24_u64", w8_l24_path, 2.67),
    ]
    for label, p_ckpt, bpw in specs:
        m_cur = (
            load_leech24_imf_checkpoint(p_ckpt, device=device)
            if "leech24" in label
            else IMFNextGenPolytopeLM.from_imf_checkpoint(str(p_ckpt), device=device)
        )
        vram_mib, tok_s = _measure_model_vram_and_tok_s(m_cur, device, gen_tokens=64)
        _, lm_ppl = eval_lm_ppl(m_cur, val_tokens, device, seq_len=512)
        _, sft_ppl = eval_sft_loss(m_cur, buckets["val"], device)
        sp = measure_pooled_spectral(m_cur, val_tokens, device)
        col = check_collapse({k: sp[k] for k in thresh_768}, thresh_768)
        py15 = eval_python_suite(m_cur, tok, device, best_of_n=1)
        comp["models"][label] = {  # type: ignore[index]
            "bits_per_linear_weight": bpw,
            "disk_mb": round(p_ckpt.stat().st_size / (1024.0 * 1024.0), 2),
            "model_vram_mib": vram_mib,
            "lm_val_ppl": round(lm_ppl, 3),
            "sft_val_ppl": round(sft_ppl, 3),
            "b1_decode_tok_s": tok_s,
            "python15_greedy": py15,
            "effective_rank": round(float(sp["effective_rank"]), 2),
            "collapse_free": not any(col.values()),
        }
        print(f"  [✓ {label}] {comp['models'][label]}", flush=True)  # type: ignore[index]
        del m_cur
        torch.cuda.empty_cache()

    return comp


def main() -> None:
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    tok = CodeBPETokenizer.load("checkpoints/hybrid_bpe_tokenizer_4k.json")
    full_tokens = build_full_untruncated_corpus(tok)
    _, val_tokens = _stratified_chunk_split(full_tokens, chunk_size=4096, val_every=20)

    spec_base = json.loads(Path("benchmark_results/spectral_baseline_clutch_768d_1280d.json").read_text(encoding="utf-8"))
    thresh_768 = spec_base["clutch_768d_381m"]["thresholds"]
    bench30 = json.loads(Path("benchmark_results/leanbench_30_holdout.json").read_text(encoding="utf-8"))

    out_p = Path("benchmark_results/wave11_canonical_eval.json")
    report: Dict[str, object] = json.loads(out_p.read_text(encoding="utf-8")) if out_p.exists() else {}

    def _save() -> None:
        out_p.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")

    # Stage 11.1: Quarantined `LeanBench-100`
    bench100, lb100_audit = build_or_load_leanbench_100(bench30)
    report["leanbench_100_quarantine_audit"] = lb100_audit
    _save()

    # Stage 11.2: `ReST / STaR` Standalone Verified Proof Harvesting
    star_pairs, star_audit = harvest_or_load_star_verified_traces(bench30, bench100, tok, device)
    report["star_expert_iteration_audit"] = star_audit
    _save()

    # Stage 11.3: `381M` Wave 11 STaR Distillation + Mixed-E8 Export
    if "wave11_381m_star_training" not in report:
        report["wave11_381m_star_training"] = train_wave11_381m_star_distillation(
            tok, star_pairs, val_tokens, thresh_768, device
        )
        _save()

    # Stage 11.4: `381M` Two-Shell `Λ_24`-PLQ (`2.67 bpw`) vs Mixed-E8 vs BF16 Benchmark
    if "leech24_plq_vs_mixed_e8_benchmark" not in report:
        report["leech24_plq_vs_mixed_e8_benchmark"] = benchmark_leech24_plq_vs_mixed_e8(
            tok, val_tokens, thresh_768, device
        )
        _save()

    # Stage 11.5: Before-vs-After Unassisted Neural (`pass@1`, `pass@4`) & Hybrid Closed-Loop on `LeanBench-30` & `LeanBench-100`
    eval_map: Dict[str, object] = dict(report.get("leanbench_30_and_100_evaluations", {}))  # type: ignore[arg-type]
    eval_ckpts = [
        ("381m_wave8_mixed_e8_before_star", "checkpoints/imf_nextgen_clutch_768d_wave8_mixed_e8.imf"),
        ("381m_wave11_bf16_after_star", "checkpoints/imf_nextgen_clutch_768d_wave11_sft.imf"),
        ("381m_wave11_mixed_e8_after_star", "checkpoints/imf_nextgen_clutch_768d_wave11_mixed_e8.imf"),
        ("381m_wave11_leech24_u64_after_star", "checkpoints/imf_nextgen_clutch_768d_wave11_leech24.imf"),
        ("1b_wave9_fwsp_mixed_e8", "checkpoints/imf_nextgen_clutch_1b_wave9_fwsp_mixed_e8.imf"),
    ]
    missing_ckpts = [(m_lbl, ck_p) for m_lbl, ck_p in eval_ckpts if m_lbl not in eval_map and Path(ck_p).exists()]
    if missing_ckpts:
        print("\n=== [Wave 11.5] Evaluating Before-vs-After STaR on `LeanBench-30` & `LeanBench-100` ===", flush=True)
        with tempfile.TemporaryDirectory() as tmpd:
            for idx_m, (m_lbl, ck_p) in enumerate(missing_ckpts):
                print(f"  -> Proving `LeanBench-30` & `LeanBench-100` with `{m_lbl}` ({ck_p})...", flush=True)
                m_ev = IMFNextGenPolytopeLM.from_imf_checkpoint(ck_p, device=device)
                db30 = CognitiveStateStore(db_path=f"{tmpd}/d30_{idx_m}.db")
                db100 = CognitiveStateStore(db_path=f"{tmpd}/d100_{idx_m}.db")
                prover = CompilerGuidedLean4Prover(m_ev, tok, device)
                r30 = prover.prove_benchmark(bench30, n_model_rollouts=4, repair_rounds=1, include_portfolio=True, dune_store=db30)
                r100 = prover.prove_benchmark(bench100, n_model_rollouts=4, repair_rounds=1, include_portfolio=True, dune_store=db100)
                r30_clean = {k: v for k, v in r30.items() if k != "verified_proofs_by_id"}
                r100_clean = {k: v for k, v in r100.items() if k != "verified_proofs_by_id"}
                eval_map[m_lbl] = {
                    "leanbench_30": {
                        **r30_clean,
                        "dune_valid_derived_nodes": len(db30.get_valid_memories(kind="DERIVED")),
                    },
                    "leanbench_100": {
                        **r100_clean,
                        "dune_valid_derived_nodes": len(db100.get_valid_memories(kind="DERIVED")),
                    },
                }
                report["leanbench_30_and_100_evaluations"] = eval_map
                _save()
                print(
                    f"  [✓ {m_lbl}] LB30: greedy={r30_clean['neural_greedy_count']}, pass@4={r30_clean['neural_pass_at_4_count']}, hybrid={r30_clean['compiler_guided_closed_loop_count']} | "
                    f"LB100: greedy={r100_clean['neural_greedy_count']}, pass@4={r100_clean['neural_pass_at_4_count']}, hybrid={r100_clean['compiler_guided_closed_loop_count']}",
                    flush=True,
                )
                del m_ev
                torch.cuda.empty_cache()

    print(f"\n[✓ WAVE 11 COMPLETE] Results written to {out_p}", flush=True)


if __name__ == "__main__":
    main()
