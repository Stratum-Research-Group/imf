#!/usr/bin/env python3
"""
Wave 3 Canonical Zero-Leakage Benchmark & Pooled SpectralMonitor PCA Audit
==========================================================================
Evaluates all Wave 3 models (`381M` Wave 3 BF16 & `144 MiB` Mixed-E8, `1.054B` Isotropic BF16
& `379.51 MiB` Mixed-E8 + Matched `1.054B`-Distilled `15.28M` Mixed-E8 `CUDAGraph` Drafter) on:
  - Strictly quarantined `HumanEval-164` (`0%` overlap, unbiased `pass@1` + `pass@4`)
  - Strictly quarantined `GSM8K-20` (`gsm8k[-20:]`, PAL `def solve():` `pass@1` & `sc@4`)
  - Strictly quarantined `MBPP-25` (`mbpp[-25:]`) & `Python-15`
  - `Lean 4` (`T=2048` on `381M`, `T=512` on `1.054B`)
  - Pooled `SpectralMonitor` PCA (`16` equal `T=512` groups = `8,192` tokens, 95% cluster-bootstrap CIs)
    + `check_collapse()` against `benchmark_results/spectral_baseline_clutch_768d_1280d.json`
  - `1.054B` + `1.054B`-matched `15.28M` Mixed-E8 `CUDAGraph` `K=4` acceptance rate & `B=1 tok/s`.
"""

import glob
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import torch

from imf.code_bpe_tokenizer import CodeBPETokenizer
from imf.nextgen_polytope_lm import IMFNextGenPolytopeLM
from imf.spectral_diagnostics import SpectralMonitor, check_collapse
from scripts.eval_all_8_upgrades import eval_lean4_long, eval_python_suite, verify_checkpoint_8d_e8_parity
from scripts.eval_wave2_humaneval_gsm8k_1b import (
    eval_humaneval_164,
    eval_strict_gsm8k_20_pal,
    eval_strict_mbpp_25,
)


def pooled_pca_audit(model: IMFNextGenPolytopeLM, batches: list[torch.Tensor], thresholds: dict) -> dict:
    model.eval()
    mon = SpectralMonitor(model.d_model)
    model.spectral_monitor = mon
    with torch.inference_mode(), torch.amp.autocast("cuda", dtype=torch.bfloat16):
        for xb in batches:
            _ = model(xb)
    model.spectral_monitor = None
    rep = mon.report()
    ci_er = mon.cluster_bootstrap_ci("effective_rank", n_boot=300, seed=42)
    ci_pr = mon.cluster_bootstrap_ci("participation_ratio", n_boot=300, seed=42)
    m_sub = {k: float(rep[k]) for k in thresholds}
    col = check_collapse(m_sub, thresholds)
    return {
        "n_samples": int(rep["n_samples"]),
        "n_groups": len(batches),
        "dim": int(rep["dim"]),
        "max_rank": int(rep["max_rank"]),
        "n_components_95": int(rep["n_components_95"]),
        "effective_rank": round(float(rep["effective_rank"]), 2),
        "effective_rank_cluster_ci95": [round(ci_er["lo"], 2), round(ci_er["hi"], 2)],
        "participation_ratio": round(float(rep["participation_ratio"]), 2),
        "participation_ratio_cluster_ci95": [round(ci_pr["lo"], 2), round(ci_pr["hi"], 2)],
        "top1_ratio": round(float(rep["top1_ratio"]), 4),
        "total_variance": round(float(rep["total_variance"]), 2),
        "collapse_violations": col,
        "collapse_free": not any(col.values()),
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

    out_path = Path("benchmark_results/wave3_isotropy_corpus_drafter_eval.json")
    report: dict = json.loads(out_path.read_text(encoding="utf-8")) if out_path.exists() else {}

    def _save() -> None:
        out_path.write_text(json.dumps(report, indent=2) + "\n")

    # 1. 381M Wave 3 BF16
    if "model_381m_wave3_bf16" not in report:
        print("[1/4] Evaluating 381M Wave 3 BF16...", flush=True)
        m381 = IMFNextGenPolytopeLM.from_imf_checkpoint("checkpoints/imf_nextgen_clutch_768d_wave3_sft.imf", device=device)
        report["model_381m_wave3_bf16"] = {
            **eval_strict_gsm8k_20_pal(m381, tok, device),
            **eval_strict_mbpp_25(m381, tok, device),
            "python15_greedy": eval_python_suite(m381, tok, device, best_of_n=1),
            "python15_pass_at_4": eval_python_suite(m381, tok, device, best_of_n=4),
            **eval_humaneval_164(m381, tok, device, n_samples=4),
            **eval_lean4_long(m381, tok, device, T=2048),
            "spectral_pca_pooled": pooled_pca_audit(m381, pca_batches, th768),
        }
        _save()
        print("[1/4 DONE]", json.dumps(report["model_381m_wave3_bf16"]), flush=True)
        del m381
        torch.cuda.empty_cache()

    # 2. 381M Wave 3 Mixed-E8 + 15.28M Mixed-E8 (`144.01 MiB`)
    if "model_381m_wave3_mixed_e8_pair" not in report:
        print("[2/4] Evaluating 381M Wave 3 Mixed-E8 + 15.28M Coprocessor...", flush=True)
        mem0 = torch.cuda.memory_allocated()
        t381_e8 = IMFNextGenPolytopeLM.from_imf_checkpoint("checkpoints/imf_nextgen_clutch_768d_wave3_mixed_e8.imf", device=device)
        vram_381 = (torch.cuda.memory_allocated() - mem0) / (1024 * 1024)
        d15_381 = IMFNextGenPolytopeLM.from_imf_checkpoint("checkpoints/imf_symplectic_drafter_15m_mixed_e8.imf", device=device)
        report["model_381m_wave3_mixed_e8_pair"] = {
            "dual_vram_mib": round(vram_381 + 7.30, 2),
            **eval_strict_gsm8k_20_pal(t381_e8, tok, device),
            "python15_greedy": eval_python_suite(t381_e8, tok, device, drafter=d15_381, best_of_n=1),
            "python15_pass_at_4": eval_python_suite(t381_e8, tok, device, drafter=d15_381, best_of_n=4),
            **eval_humaneval_164(t381_e8, tok, device, n_samples=4),
            "spectral_pca_pooled": pooled_pca_audit(t381_e8, pca_batches, th768),
            **verify_checkpoint_8d_e8_parity("checkpoints/imf_nextgen_clutch_768d_wave3_mixed_e8.imf"),
        }
        _save()
        print("[2/4 DONE]", json.dumps(report["model_381m_wave3_mixed_e8_pair"]), flush=True)
        del t381_e8, d15_381
        torch.cuda.empty_cache()

    # 3. 1.054B Isotropic BF16
    if "model_1b_isotropic_bf16" not in report:
        print("[3/4] Evaluating 1.054B Isotropic BF16...", flush=True)
        m1b = IMFNextGenPolytopeLM.from_imf_checkpoint("checkpoints/imf_nextgen_clutch_1b_iso_sft.imf", device=device)
        report["model_1b_isotropic_bf16"] = {
            **eval_strict_gsm8k_20_pal(m1b, tok, device),
            **eval_strict_mbpp_25(m1b, tok, device),
            "python15_greedy": eval_python_suite(m1b, tok, device, best_of_n=1),
            "python15_pass_at_4": eval_python_suite(m1b, tok, device, best_of_n=4),
            **eval_humaneval_164(m1b, tok, device, n_samples=4),
            **eval_lean4_long(m1b, tok, device, T=512),
            "spectral_pca_pooled": pooled_pca_audit(m1b, pca_batches, th1280),
        }
        _save()
        print("[3/4 DONE]", json.dumps(report["model_1b_isotropic_bf16"]), flush=True)
        del m1b
        torch.cuda.empty_cache()

    # 4. 1.054B Isotropic Mixed-E8 + Matched 1.054B-Distilled 15.28M Mixed-E8 `CUDAGraph` Coprocessor (`379.51 MiB`)
    if "model_1b_isotropic_mixed_e8_matched_coprocessor" not in report:
        print("[4/4] Evaluating 1.054B Isotropic Mixed-E8 + 1B-Matched 15.28M CUDAGraph Coprocessor...", flush=True)
        mem1 = torch.cuda.memory_allocated()
        t1b_e8 = IMFNextGenPolytopeLM.from_imf_checkpoint("checkpoints/imf_nextgen_clutch_1b_iso_mixed_e8.imf", device=device)
        vram_1b = (torch.cuda.memory_allocated() - mem1) / (1024 * 1024)
        mem_d = torch.cuda.memory_allocated()
        d15_1b = IMFNextGenPolytopeLM.from_imf_checkpoint("checkpoints/imf_symplectic_drafter_15m_1b_mixed_e8.imf", device=device)
        vram_d = (torch.cuda.memory_allocated() - mem_d) / (1024 * 1024)

        pids = torch.tensor(
            [tok.encode("### Instruction:\nWrite a Python function `reverse_string(s)` to reverse a string.\n### Response:\n")],
            dtype=torch.long,
            device=device,
        )
        with torch.inference_mode(), torch.amp.autocast("cuda", dtype=torch.bfloat16):
            _ = t1b_e8.generate_speculative(d15_1b, pids, max_new_tokens=16, K=4, use_cudagraph=False)
            torch.cuda.synchronize()
            t_ng = time.perf_counter()
            _, st_ng = t1b_e8.generate_speculative(d15_1b, pids, max_new_tokens=64, K=4, use_cudagraph=False, return_stats=True)
            torch.cuda.synchronize()
            ng_tps = 64.0 / (time.perf_counter() - t_ng)

            gs1b = (t1b_e8.init_cudagraph_state(256, device), d15_1b.init_cudagraph_state(256, device))
            _ = t1b_e8.generate_speculative(d15_1b, pids, max_new_tokens=32, K=4, use_cudagraph=True, graph_states=gs1b)
            torch.cuda.synchronize()
            t_cg = time.perf_counter()
            for _ in range(3):
                _, st_cg = t1b_e8.generate_speculative(d15_1b, pids, max_new_tokens=64, K=4, use_cudagraph=True, graph_states=gs1b, return_stats=True)
            torch.cuda.synchronize()
            cg_tps = (3 * 64.0) / (time.perf_counter() - t_cg)

        report["model_1b_isotropic_mixed_e8_matched_coprocessor"] = {
            "teacher_vram_mib": round(vram_1b, 2),
            "drafter_vram_mib": round(vram_d, 2),
            "dual_coprocessor_vram_mib": round(vram_1b + vram_d, 2),
            "nograph_speculative_tok_s": round(ng_tps, 1),
            "cudagraph_speculative_tok_s": round(cg_tps, 1),
            "cudagraph_speedup_x": round(cg_tps / max(1e-6, ng_tps), 2),
            "speculative_k4_accept_rate": round(st_cg["accept_rate"], 4),
            **eval_strict_gsm8k_20_pal(t1b_e8, tok, device),
            "python15_greedy": eval_python_suite(t1b_e8, tok, device, drafter=d15_1b, best_of_n=1),
            "python15_pass_at_4": eval_python_suite(t1b_e8, tok, device, drafter=d15_1b, best_of_n=4),
            **eval_humaneval_164(t1b_e8, tok, device, n_samples=4),
            **eval_lean4_long(t1b_e8, tok, device, T=512),
            "spectral_pca_pooled": pooled_pca_audit(t1b_e8, pca_batches, th1280),
            **verify_checkpoint_8d_e8_parity("checkpoints/imf_nextgen_clutch_1b_iso_mixed_e8.imf"),
            "drafter_e8_parity": verify_checkpoint_8d_e8_parity("checkpoints/imf_symplectic_drafter_15m_1b_mixed_e8.imf"),
        }
        _save()

    print(json.dumps(report, indent=2), flush=True)


if __name__ == "__main__":
    main()
