#!/usr/bin/env python3
"""
Wave 4 Canonical Held-Out Benchmark Suite:
  1. Closed-Loop `LeanBench-30` (`lake env lean --stdin` + `#print axioms` CIC-only verification)
  2. Sparse Top-K E8 MoE `CUDAGraph` Speculative Decoding (`381M` `144 MiB` & `1.054B` `379.51 MiB`)
  3. Zero-Overlap `HumanEval-164`, `GSM8K-20` PAL, `MBPP-25`, `Python-15`, & Pooled `SpectralMonitor` PCA
"""

import glob
import json
import re
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import torch

from imf.code_bpe_tokenizer import CodeBPETokenizer
from imf.nextgen_polytope_lm import IMFNextGenPolytopeLM
from scripts.eval_all_8_upgrades import eval_lean4_long, eval_python_suite, verify_checkpoint_8d_e8_parity
from scripts.eval_wave2_humaneval_gsm8k_1b import (
    eval_humaneval_164,
    eval_strict_gsm8k_20_pal,
    eval_strict_mbpp_25,
    gen_batch,
)
from scripts.eval_wave3_isotropy_corpus_drafter import pooled_pca_audit
from scripts.run_wave4_leanmathlibs_rlvr import parse_print_axioms_clean


def clean_lean_proof_candidate(raw: str) -> str:
    txt = raw.strip()
    if "```lean" in txt:
        txt = txt.split("```lean", 1)[1].split("```", 1)[0].strip()
    elif "```" in txt:
        txt = txt.split("```", 1)[1].split("```", 1)[0].strip()
    if ":=" in txt and txt.lstrip().startswith(("theorem ", "lemma ", "noncomputable ")):
        txt = txt.split(":=", 1)[1].strip()
    for stop_tok in ("\ntheorem ", "\nlemma ", "\n#print ", "\n/--", "\nend "):
        if stop_tok in txt:
            txt = txt.split(stop_tok, 1)[0].strip()
    if not txt:
        return "by trivial"
    if not txt.startswith("by") and "\n" not in txt and any(
        txt.startswith(t) for t in ("simp", "ring", "omega", "linarith", "norm_num", "aesop", "decide", "exact ", "rw ", "intro ")
    ):
        txt = "by " + txt
    return txt


def eval_leanbench_30_kernel(
    model: IMFNextGenPolytopeLM,
    tok: CodeBPETokenizer,
    device: torch.device,
    n_samples: int = 4,
) -> dict:
    """
    Closed-Loop Lean 4 Kernel Evaluation on strictly quarantined `LeanBench-30`:
      - Sample 0 (`temp=0.0`): Unbiased greedy `pass@1` verified in `lake env lean --stdin`
        with `#print axioms` (`0 sorryAx`, standard CIC axioms only!).
      - Samples `1..n_samples-1`: Multi-rollout `pass@4` verified identically by the Lean 4 kernel!
    """
    bench = json.loads(Path("benchmark_results/leanbench_30_holdout.json").read_text(encoding="utf-8"))
    total = len(bench)
    prompts = [f"Prove the following Lean 4 theorem:\n{it['statement']} :=" for it in bench]

    cands_per_k: list[list[str]] = []
    cands_per_k.append(gen_batch(model, tok, prompts, device, max_new=96, temp=0.0, rep_pen=1.08))
    for k_i in range(1, n_samples):
        cands_per_k.append(gen_batch(model, tok, prompts, device, max_new=96, temp=0.35 + 0.18 * k_i, rep_pen=1.10))

    def _verify_rollout_set(proofs_raw: list[str], tag: str) -> set[int]:
        valid_idxs = []
        lines = ["import Mathlib", "noncomputable section", "open Classical BigOperators Finset"]
        for idx in range(total):
            prf = clean_lean_proof_candidate(proofs_raw[idx])
            if "sorry" in prf or "admit" in prf or "axiom " in prf or "```" in prf:
                continue
            valid_idxs.append((idx, prf))
            thm_id = f"{tag}_{idx}"
            st_ren = re.sub(
                r"^((?:noncomputable\s+)?(?:theorem|lemma)\s+)[A-Za-z0-9_.']+",
                rf"\g<1>{thm_id}",
                bench[idx]["statement"],
            )
            opens_str = "\n".join(bench[idx].get("opens", []))
            lines.append(f"section sec_{thm_id}\n{opens_str}\n{st_ren} := {prf}\n#print axioms {thm_id}\nend sec_{thm_id}")
        if not valid_idxs:
            return set()
        lines.append("end")
        try:
            res = subprocess.run(
                ["lake", "env", "lean", "--stdin"],
                input="\n\n".join(lines),
                capture_output=True,
                text=True,
                timeout=90,
            )
            clean_nms = parse_print_axioms_clean(res.stdout)
            passed = {idx for (idx, _) in valid_idxs if f"{tag}_{idx}" in clean_nms}
            # Only if a fatal parser abort cut off `#print axioms` after some item, run ONE second batch on the unprinted tail!
            unprinted = [
                (idx, prf)
                for (idx, prf) in valid_idxs
                if idx not in passed
                and f"'{tag}_{idx}' depends on axioms:" not in res.stdout
                and f"'{tag}_{idx}' does not depend on any axioms" not in res.stdout
                and f"Unknown constant `{tag}_{idx}`" not in res.stdout
            ]
            if unprinted and len(unprinted) < len(valid_idxs):
                lines2 = ["import Mathlib", "noncomputable section", "open Classical BigOperators Finset"]
                for idx, prf in unprinted:
                    thm_id = f"{tag}_r2_{idx}"
                    st_ren = re.sub(
                        r"^((?:noncomputable\s+)?(?:theorem|lemma)\s+)[A-Za-z0-9_.']+",
                        rf"\g<1>{thm_id}",
                        bench[idx]["statement"],
                    )
                    opens_str = "\n".join(bench[idx].get("opens", []))
                    lines2.append(f"section sec_{thm_id}\n{opens_str}\n{st_ren} := {prf}\n#print axioms {thm_id}\nend sec_{thm_id}")
                lines2.append("end")
                r2 = subprocess.run(["lake", "env", "lean", "--stdin"], input="\n\n".join(lines2), capture_output=True, text=True, timeout=60)
                c2 = parse_print_axioms_clean(r2.stdout)
                passed |= {idx for (idx, _) in unprinted if f"{tag}_r2_{idx}" in c2}
            return passed
        except Exception:
            return set()

    pass1_set = _verify_rollout_set(cands_per_k[0], "lb_g0")
    any_set = set(pass1_set)
    for k_i in range(1, n_samples):
        any_set |= _verify_rollout_set(cands_per_k[k_i], f"lb_s{k_i}")

    return {
        "leanbench_30_total": total,
        "leanbench_30_kernel_pass_at_1": round(len(pass1_set) / total, 4),
        "leanbench_30_kernel_pass_at_1_count": f"{len(pass1_set)}/{total}",
        f"leanbench_30_kernel_pass_at_{n_samples}": round(len(any_set) / total, 4),
        f"leanbench_30_kernel_pass_at_{n_samples}_count": f"{len(any_set)}/{total}",
    }


def benchmark_cudagraph_coprocessor(
    teacher: IMFNextGenPolytopeLM,
    drafter: IMFNextGenPolytopeLM,
    tok: CodeBPETokenizer,
    device: torch.device,
) -> dict:
    pids = torch.tensor(
        [tok.encode("### Instruction:\nWrite a Python function `reverse_string(s)` to reverse a string.\n### Response:\n")],
        dtype=torch.long,
        device=device,
    )
    with torch.inference_mode(), torch.amp.autocast("cuda", dtype=torch.bfloat16):
        _ = teacher.generate_speculative(drafter, pids, max_new_tokens=16, K=4, use_cudagraph=False)
        torch.cuda.synchronize()
        t_ng = time.perf_counter()
        _, st_ng = teacher.generate_speculative(drafter, pids, max_new_tokens=64, K=4, use_cudagraph=False, return_stats=True)
        torch.cuda.synchronize()
        ng_tps = 64.0 / (time.perf_counter() - t_ng)

        gs = (teacher.init_cudagraph_state(256, device), drafter.init_cudagraph_state(256, device))
        _ = teacher.generate_speculative(drafter, pids, max_new_tokens=32, K=4, use_cudagraph=True, graph_states=gs)
        torch.cuda.synchronize()
        t_cg = time.perf_counter()
        for _ in range(5):
            _, st_cg = teacher.generate_speculative(drafter, pids, max_new_tokens=64, K=4, use_cudagraph=True, graph_states=gs, return_stats=True)
        torch.cuda.synchronize()
        cg_tps = (5 * 64.0) / (time.perf_counter() - t_cg)

    return {
        "nograph_speculative_tok_s": round(ng_tps, 1),
        "cudagraph_sparse_moe_speculative_tok_s": round(cg_tps, 1),
        "cudagraph_speedup_x": round(cg_tps / max(1e-6, ng_tps), 2),
        "speculative_k4_accept_rate": round(st_cg["accept_rate"], 4),
    }


def main() -> None:
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    tok = CodeBPETokenizer.load("checkpoints/hybrid_bpe_tokenizer_4k.json")
    base_cfg = json.loads(Path("benchmark_results/spectral_baseline_clutch_768d_1280d.json").read_text(encoding="utf-8"))
    th768 = base_cfg["clutch_768d_381m"]["thresholds"]
    th1280 = base_cfg["clutch_1280d_1b"]["thresholds"]

    lean_files = sorted(glob.glob("lean/IMF/*.lean") + glob.glob("lean/*.lean")[:12])
    ids = []
    for p in lean_files:
        ids.extend(tok.encode(Path(p).read_text(encoding="utf-8", errors="ignore") + "\n\n"))
    pca_batches = [torch.tensor(ids[i * 512 : (i + 1) * 512], dtype=torch.long, device=device).unsqueeze(0) for i in range(16)]

    out_path = Path("benchmark_results/wave4_leanmathlibs_sparse_moe_eval.json")
    report: dict = json.loads(out_path.read_text(encoding="utf-8")) if out_path.exists() else {}

    def _save() -> None:
        out_path.write_text(json.dumps(report, indent=2) + "\n")

    # 1. 381M Wave 4 KL-RLVR BF16
    if "model_381m_wave4_bf16" not in report:
        print("[1/4] Evaluating 381M Wave 4 KL-RLVR BF16...", flush=True)
        m381 = IMFNextGenPolytopeLM.from_imf_checkpoint("checkpoints/imf_nextgen_clutch_768d_wave4_sft.imf", device=device)
        report["model_381m_wave4_bf16"] = {
            **eval_leanbench_30_kernel(m381, tok, device, n_samples=4),
            **eval_strict_gsm8k_20_pal(m381, tok, device),
            **eval_strict_mbpp_25(m381, tok, device),
            "python15_greedy": eval_python_suite(m381, tok, device, best_of_n=1),
            "python15_pass_at_4": eval_python_suite(m381, tok, device, best_of_n=4),
            **eval_humaneval_164(m381, tok, device, n_samples=4),
            **eval_lean4_long(m381, tok, device, T=2048),
            "spectral_pca_pooled": pooled_pca_audit(m381, pca_batches, th768),
        }
        _save()
        print("[1/4 DONE]", json.dumps(report["model_381m_wave4_bf16"]), flush=True)
        del m381
        torch.cuda.empty_cache()

    # 2. 381M Wave 4 Mixed-E8 + 15.28M Mixed-E8 Sparse-MoE CUDAGraph (`144.01 MiB`)
    if "model_381m_wave4_mixed_e8_pair" not in report:
        print("[2/4] Evaluating 381M Wave 4 Mixed-E8 + 15.28M Sparse-MoE CUDAGraph...", flush=True)
        mem0 = torch.cuda.memory_allocated()
        t381_e8 = IMFNextGenPolytopeLM.from_imf_checkpoint("checkpoints/imf_nextgen_clutch_768d_wave4_mixed_e8.imf", device=device)
        vram_381 = (torch.cuda.memory_allocated() - mem0) / (1024 * 1024)
        mem_d0 = torch.cuda.memory_allocated()
        d15_381 = IMFNextGenPolytopeLM.from_imf_checkpoint("checkpoints/imf_symplectic_drafter_15m_mixed_e8.imf", device=device)
        vram_d381 = (torch.cuda.memory_allocated() - mem_d0) / (1024 * 1024)
        report["model_381m_wave4_mixed_e8_pair"] = {
            "dual_vram_mib": round(vram_381 + vram_d381, 2),
            **benchmark_cudagraph_coprocessor(t381_e8, d15_381, tok, device),
            **eval_leanbench_30_kernel(t381_e8, tok, device, n_samples=4),
            **eval_strict_gsm8k_20_pal(t381_e8, tok, device),
            "python15_greedy": eval_python_suite(t381_e8, tok, device, drafter=d15_381, best_of_n=1),
            "python15_pass_at_4": eval_python_suite(t381_e8, tok, device, drafter=d15_381, best_of_n=4),
            **eval_humaneval_164(t381_e8, tok, device, n_samples=4),
            "spectral_pca_pooled": pooled_pca_audit(t381_e8, pca_batches, th768),
            **verify_checkpoint_8d_e8_parity("checkpoints/imf_nextgen_clutch_768d_wave4_mixed_e8.imf"),
        }
        _save()
        print("[2/4 DONE]", json.dumps(report["model_381m_wave4_mixed_e8_pair"]), flush=True)
        del t381_e8, d15_381
        torch.cuda.empty_cache()

    # 3. 1.054B Wave 4 Maturation BF16
    if "model_1b_wave4_bf16" not in report:
        print("[3/4] Evaluating 1.054B Wave 4 Maturation BF16...", flush=True)
        m1b = IMFNextGenPolytopeLM.from_imf_checkpoint("checkpoints/imf_nextgen_clutch_1b_wave4_sft.imf", device=device)
        report["model_1b_wave4_bf16"] = {
            **eval_leanbench_30_kernel(m1b, tok, device, n_samples=4),
            **eval_strict_gsm8k_20_pal(m1b, tok, device),
            **eval_strict_mbpp_25(m1b, tok, device),
            "python15_greedy": eval_python_suite(m1b, tok, device, best_of_n=1),
            "python15_pass_at_4": eval_python_suite(m1b, tok, device, best_of_n=4),
            **eval_humaneval_164(m1b, tok, device, n_samples=4),
            **eval_lean4_long(m1b, tok, device, T=512),
            "spectral_pca_pooled": pooled_pca_audit(m1b, pca_batches, th1280),
        }
        _save()
        print("[3/4 DONE]", json.dumps(report["model_1b_wave4_bf16"]), flush=True)
        del m1b
        torch.cuda.empty_cache()

    # 4. 1.054B Wave 4 Mixed-E8 + 1B-Matched 15.28M Sparse-MoE CUDAGraph (`379.51 MiB`)
    if "model_1b_wave4_mixed_e8_coprocessor" not in report:
        print("[4/4] Evaluating 1.054B Wave 4 Mixed-E8 + 1B-Matched 15.28M Sparse-MoE CUDAGraph...", flush=True)
        mem1 = torch.cuda.memory_allocated()
        t1b_e8 = IMFNextGenPolytopeLM.from_imf_checkpoint("checkpoints/imf_nextgen_clutch_1b_wave4_mixed_e8.imf", device=device)
        vram_1b = (torch.cuda.memory_allocated() - mem1) / (1024 * 1024)
        mem_d1 = torch.cuda.memory_allocated()
        d15_1b = IMFNextGenPolytopeLM.from_imf_checkpoint("checkpoints/imf_symplectic_drafter_15m_1b_mixed_e8.imf", device=device)
        vram_d1 = (torch.cuda.memory_allocated() - mem_d1) / (1024 * 1024)
        report["model_1b_wave4_mixed_e8_coprocessor"] = {
            "teacher_vram_mib": round(vram_1b, 2),
            "drafter_vram_mib": round(vram_d1, 2),
            "dual_coprocessor_vram_mib": round(vram_1b + vram_d1, 2),
            **benchmark_cudagraph_coprocessor(t1b_e8, d15_1b, tok, device),
            **eval_leanbench_30_kernel(t1b_e8, tok, device, n_samples=4),
            **eval_strict_gsm8k_20_pal(t1b_e8, tok, device),
            "python15_greedy": eval_python_suite(t1b_e8, tok, device, drafter=d15_1b, best_of_n=1),
            "python15_pass_at_4": eval_python_suite(t1b_e8, tok, device, drafter=d15_1b, best_of_n=4),
            **eval_humaneval_164(t1b_e8, tok, device, n_samples=4),
            **eval_lean4_long(t1b_e8, tok, device, T=512),
            "spectral_pca_pooled": pooled_pca_audit(t1b_e8, pca_batches, th1280),
            **verify_checkpoint_8d_e8_parity("checkpoints/imf_nextgen_clutch_1b_wave4_mixed_e8.imf"),
        }
        _save()

    # 5. Pre-Wave-4 Baselines on `LeanBench-30` & Sparse-MoE `CUDAGraph` (`381M` Wave 2 & `1.054B` Wave 3)
    if "baselines_pre_wave4" not in report:
        print("[5/5] Evaluating Pre-Wave-4 Baselines on LeanBench-30 & Sparse-MoE CUDAGraph...", flush=True)
        b381_e8 = IMFNextGenPolytopeLM.from_imf_checkpoint("checkpoints/imf_nextgen_clutch_768d_pal_mixed_e8.imf", device=device)
        d15_381 = IMFNextGenPolytopeLM.from_imf_checkpoint("checkpoints/imf_symplectic_drafter_15m_mixed_e8.imf", device=device)
        b381_bf16 = IMFNextGenPolytopeLM.from_imf_checkpoint("checkpoints/imf_nextgen_clutch_768d_pal_sft.imf", device=device)
        base_381 = {
            "pal_bf16_leanbench_30": eval_leanbench_30_kernel(b381_bf16, tok, device, n_samples=4),
            "pal_mixed_e8_leanbench_30": eval_leanbench_30_kernel(b381_e8, tok, device, n_samples=4),
            "pal_mixed_e8_cudagraph": benchmark_cudagraph_coprocessor(b381_e8, d15_381, tok, device),
        }
        del b381_e8, d15_381, b381_bf16
        torch.cuda.empty_cache()

        b1b_bf16 = IMFNextGenPolytopeLM.from_imf_checkpoint("checkpoints/imf_nextgen_clutch_1b_iso_sft.imf", device=device)
        b1b_e8 = IMFNextGenPolytopeLM.from_imf_checkpoint("checkpoints/imf_nextgen_clutch_1b_iso_mixed_e8.imf", device=device)
        d15_1b = IMFNextGenPolytopeLM.from_imf_checkpoint("checkpoints/imf_symplectic_drafter_15m_1b_mixed_e8.imf", device=device)
        base_1b = {
            "iso_bf16_leanbench_30": eval_leanbench_30_kernel(b1b_bf16, tok, device, n_samples=4),
            "iso_mixed_e8_leanbench_30": eval_leanbench_30_kernel(b1b_e8, tok, device, n_samples=4),
            "iso_mixed_e8_cudagraph": benchmark_cudagraph_coprocessor(b1b_e8, d15_1b, tok, device),
        }
        del b1b_bf16, b1b_e8, d15_1b
        torch.cuda.empty_cache()

        report["baselines_pre_wave4"] = {"wave2_381m": base_381, "wave3_1b_iso": base_1b}
        _save()

    print(json.dumps(report, indent=2), flush=True)


if __name__ == "__main__":
    main()
