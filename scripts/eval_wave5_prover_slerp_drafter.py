#!/usr/bin/env python3
"""
Wave 5 Canonical Held-Out Benchmark Suite:
  1. Compiler-Guided Closed-Loop Lean 4 Prover (`imf/lean4_interactive_prover.py`) on `LeanBench-30`
     (strictly verified by `lake env lean --stdin` + `#print axioms` with `0 sorryAx`, CIC axioms only)
  2. Wave-5-Matched `15.28M` Mixed-E8 Drafter + `1.054B` Sparse-MoE `CUDAGraph` (`379.51 MiB` VRAM)
     and `381M` Sparse-MoE `CUDAGraph` (`144.01 MiB` VRAM)
  3. Zero-Overlap `HumanEval-164`, `GSM8K-20` PAL, `MBPP-25`, `Python-15`, & Pooled `SpectralMonitor` PCA
"""

import glob
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import torch

from imf.code_bpe_tokenizer import CodeBPETokenizer
from imf.fwsp_protected_editor import (
    StreamingSufficientStats,
    compile_protected_fishergate_direction,
    extract_protected_subspace,
)
from imf.lean4_interactive_prover import CompilerGuidedLean4Prover
from imf.nextgen_polytope_lm import IMFNextGenPolytopeLM
from scripts.eval_all_8_upgrades import eval_lean4_long, eval_python_suite, verify_checkpoint_8d_e8_parity
from scripts.eval_wave2_humaneval_gsm8k_1b import (
    eval_humaneval_164,
    eval_strict_gsm8k_20_pal,
    eval_strict_mbpp_25,
)
from scripts.eval_wave3_isotropy_corpus_drafter import pooled_pca_audit
from scripts.eval_wave4_leanmathlibs_sparse_moe import benchmark_cudagraph_coprocessor


def main() -> None:
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    tok = CodeBPETokenizer.load("checkpoints/hybrid_bpe_tokenizer_4k.json")
    bench30 = json.loads(Path("benchmark_results/leanbench_30_holdout.json").read_text(encoding="utf-8"))
    base_cfg = json.loads(Path("benchmark_results/spectral_baseline_clutch_768d_1280d.json").read_text(encoding="utf-8"))
    th768 = base_cfg["clutch_768d_381m"]["thresholds"]
    th1280 = base_cfg["clutch_1280d_1b"]["thresholds"]

    lean_files = sorted(glob.glob("lean/IMF/*.lean") + glob.glob("lean/*.lean")[:12])
    ids = []
    for p in lean_files:
        ids.extend(tok.encode(Path(p).read_text(encoding="utf-8", errors="ignore") + "\n\n"))
    pca_batches = [torch.tensor(ids[i * 512 : (i + 1) * 512], dtype=torch.long, device=device).unsqueeze(0) for i in range(16)]

    out_path = Path("benchmark_results/wave5_prover_slerp_drafter_eval.json")
    report: dict = json.loads(out_path.read_text(encoding="utf-8")) if out_path.exists() else {}

    def _save() -> None:
        out_path.write_text(json.dumps(report, indent=2) + "\n")

    # 1. 381M Wave 5 SLERP + Dual-Format BF16
    if "model_381m_wave5_bf16" not in report:
        print("[1/4] Evaluating 381M Wave 5 SLERP + Dual-Format BF16...", flush=True)
        m381 = IMFNextGenPolytopeLM.from_imf_checkpoint("checkpoints/imf_nextgen_clutch_768d_wave5_sft.imf", device=device)
        prover381 = CompilerGuidedLean4Prover(m381, tok, device)
        report["model_381m_wave5_bf16"] = {
            **prover381.prove_benchmark(bench30, n_model_rollouts=4, repair_rounds=1, include_portfolio=True),
            **eval_strict_gsm8k_20_pal(m381, tok, device),
            **eval_strict_mbpp_25(m381, tok, device),
            "python15_greedy": eval_python_suite(m381, tok, device, best_of_n=1),
            "python15_pass_at_4": eval_python_suite(m381, tok, device, best_of_n=4),
            **eval_humaneval_164(m381, tok, device, n_samples=4),
            **eval_lean4_long(m381, tok, device, T=2048),
            "spectral_pca_pooled": pooled_pca_audit(m381, pca_batches, th768),
        }
        _save()
        print("[1/4 DONE]", json.dumps(report["model_381m_wave5_bf16"]), flush=True)
        del m381
        torch.cuda.empty_cache()

    # 2. 381M Wave 5 Mixed-E8 + 15.28M Mixed-E8 Sparse-MoE CUDAGraph (`144.01 MiB`)
    if "model_381m_wave5_mixed_e8_pair" not in report:
        print("[2/4] Evaluating 381M Wave 5 Mixed-E8 + 15.28M Sparse-MoE CUDAGraph...", flush=True)
        mem0 = torch.cuda.memory_allocated()
        t381_e8 = IMFNextGenPolytopeLM.from_imf_checkpoint("checkpoints/imf_nextgen_clutch_768d_wave5_mixed_e8.imf", device=device)
        vram_381 = (torch.cuda.memory_allocated() - mem0) / (1024 * 1024)
        mem_d0 = torch.cuda.memory_allocated()
        d15_381 = IMFNextGenPolytopeLM.from_imf_checkpoint("checkpoints/imf_symplectic_drafter_15m_mixed_e8.imf", device=device)
        vram_d381 = (torch.cuda.memory_allocated() - mem_d0) / (1024 * 1024)
        prover381_e8 = CompilerGuidedLean4Prover(t381_e8, tok, device)
        report["model_381m_wave5_mixed_e8_pair"] = {
            "dual_vram_mib": round(vram_381 + vram_d381, 2),
            **benchmark_cudagraph_coprocessor(t381_e8, d15_381, tok, device),
            **prover381_e8.prove_benchmark(bench30, n_model_rollouts=4, repair_rounds=1, include_portfolio=True),
            **eval_strict_gsm8k_20_pal(t381_e8, tok, device),
            "python15_greedy": eval_python_suite(t381_e8, tok, device, drafter=d15_381, best_of_n=1),
            "python15_pass_at_4": eval_python_suite(t381_e8, tok, device, drafter=d15_381, best_of_n=4),
            **eval_humaneval_164(t381_e8, tok, device, n_samples=4),
            "spectral_pca_pooled": pooled_pca_audit(t381_e8, pca_batches, th768),
            **verify_checkpoint_8d_e8_parity("checkpoints/imf_nextgen_clutch_768d_wave5_mixed_e8.imf"),
        }
        _save()
        print("[2/4 DONE]", json.dumps(report["model_381m_wave5_mixed_e8_pair"]), flush=True)
        del t381_e8, d15_381
        torch.cuda.empty_cache()

    # 3. 1.054B Wave 5 SLERP + Dual-Format BF16
    if "model_1b_wave5_bf16" not in report:
        print("[3/4] Evaluating 1.054B Wave 5 SLERP + Dual-Format BF16...", flush=True)
        m1b = IMFNextGenPolytopeLM.from_imf_checkpoint("checkpoints/imf_nextgen_clutch_1b_wave5_sft.imf", device=device)
        prover1b = CompilerGuidedLean4Prover(m1b, tok, device)
        report["model_1b_wave5_bf16"] = {
            **prover1b.prove_benchmark(bench30, n_model_rollouts=4, repair_rounds=1, include_portfolio=True),
            **eval_strict_gsm8k_20_pal(m1b, tok, device),
            **eval_strict_mbpp_25(m1b, tok, device),
            "python15_greedy": eval_python_suite(m1b, tok, device, best_of_n=1),
            "python15_pass_at_4": eval_python_suite(m1b, tok, device, best_of_n=4),
            **eval_humaneval_164(m1b, tok, device, n_samples=4),
            **eval_lean4_long(m1b, tok, device, T=512),
            "spectral_pca_pooled": pooled_pca_audit(m1b, pca_batches, th1280),
        }
        _save()
        print("[3/4 DONE]", json.dumps(report["model_1b_wave5_bf16"]), flush=True)
        del m1b
        torch.cuda.empty_cache()

    # 4. 1.054B Wave 5 Mixed-E8 + Wave-5-Matched 15.28M Mixed-E8 Sparse-MoE CUDAGraph (`379.51 MiB`)
    if "model_1b_wave5_mixed_e8_coprocessor" not in report:
        print("[4/4] Evaluating 1.054B Wave 5 Mixed-E8 + Wave-5-Matched 15.28M Sparse-MoE CUDAGraph...", flush=True)
        mem1 = torch.cuda.memory_allocated()
        t1b_e8 = IMFNextGenPolytopeLM.from_imf_checkpoint("checkpoints/imf_nextgen_clutch_1b_wave5_mixed_e8.imf", device=device)
        vram_1b = (torch.cuda.memory_allocated() - mem1) / (1024 * 1024)
        mem_d1 = torch.cuda.memory_allocated()
        d15_1b = IMFNextGenPolytopeLM.from_imf_checkpoint("checkpoints/imf_symplectic_drafter_15m_1b_wave5_mixed_e8.imf", device=device)
        vram_d1 = (torch.cuda.memory_allocated() - mem_d1) / (1024 * 1024)
        prover1b_e8 = CompilerGuidedLean4Prover(t1b_e8, tok, device)
        report["model_1b_wave5_mixed_e8_coprocessor"] = {
            "teacher_vram_mib": round(vram_1b, 2),
            "drafter_vram_mib": round(vram_d1, 2),
            "dual_coprocessor_vram_mib": round(vram_1b + vram_d1, 2),
            **benchmark_cudagraph_coprocessor(t1b_e8, d15_1b, tok, device),
            **prover1b_e8.prove_benchmark(bench30, n_model_rollouts=4, repair_rounds=1, include_portfolio=True),
            **eval_strict_gsm8k_20_pal(t1b_e8, tok, device),
            "python15_greedy": eval_python_suite(t1b_e8, tok, device, drafter=d15_1b, best_of_n=1),
            "python15_pass_at_4": eval_python_suite(t1b_e8, tok, device, drafter=d15_1b, best_of_n=4),
            **eval_humaneval_164(t1b_e8, tok, device, n_samples=4),
            **eval_lean4_long(t1b_e8, tok, device, T=512),
            "spectral_pca_pooled": pooled_pca_audit(t1b_e8, pca_batches, th1280),
            **verify_checkpoint_8d_e8_parity("checkpoints/imf_nextgen_clutch_1b_wave5_mixed_e8.imf"),
            "drafter_8d_e8_parity": verify_checkpoint_8d_e8_parity("checkpoints/imf_symplectic_drafter_15m_1b_wave5_mixed_e8.imf"),
        }
        _save()

    # 5. Live FWSP (`Protected FisherGate`) Zero-Interference Subspace Calibration Audit on `381M` (`768D`)
    if "fwsp_protected_fishergate_audit_381m" not in report:
        print("[5/5] Auditing FWSP Protected FisherGate Zero-Interference on 381M...", flush=True)
        m_fw = IMFNextGenPolytopeLM.from_imf_checkpoint("checkpoints/imf_nextgen_clutch_768d_wave5_sft.imf", device=device)
        m_fw.eval()
        stats = StreamingSufficientStats(d_in=m_fw.d_model, device="cpu")
        pos_list, neg_list = [], []
        with torch.inference_mode(), torch.amp.autocast("cuda", dtype=torch.bfloat16):
            for b_x in pca_batches[:8]:
                h = m_fw.tok_embed(b_x)
                x0 = h
                for blk in m_fw.layers:
                    h, _ = blk(h, x_antipodal=-0.1 * x0)
                zf = m_fw.norm_f(h, -0.1 * x0).float().cpu()  # [1, 512, 768]
                stats.update(zf)
                pos_list.append(zf[:, -32:, :].reshape(-1, m_fw.d_model))
                neg_list.append(zf[:, :32, :].reshape(-1, m_fw.d_model))

        q_keep, _ = extract_protected_subspace(stats.gram, rank=64)
        d_fg = compile_protected_fishergate_direction(
            torch.cat(pos_list, dim=0),
            torch.cat(neg_list, dim=0),
            stats.covariance(),
            q_keep,
            damping=1e-2,
        )
        w_head = m_fw.lm_head.weight.detach().double().cpu()
        w_patched = w_head.clone()
        w_patched[0] = w_patched[0] + 0.5 * d_fg  # rank-1 Protected FisherGate row edit
        subspace_max_abs_drift = float(((w_patched @ q_keep) - (w_head @ q_keep)).abs().max().item())
        ortho_inner = float((q_keep.T @ d_fg).abs().max().item())
        report["fwsp_protected_fishergate_audit_381m"] = {
            "n_forward_tokens": stats.n_samples,
            "protected_rank_r": 64,
            "q_keep_dot_d_max_abs": ortho_inner,
            "protected_subspace_logit_max_drift": subspace_max_abs_drift,
            "exact_nullspace_invariance": subspace_max_abs_drift < 1e-12,
        }
        del m_fw
        torch.cuda.empty_cache()
        _save()

    print(json.dumps(report, indent=2), flush=True)


if __name__ == "__main__":
    main()
