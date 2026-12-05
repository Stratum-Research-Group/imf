#!/usr/bin/env python3
"""
Wave 6 Canonical Held-Out Benchmark Suite:
  1. Retrieval-Augmented Closed-Loop `CompilerGuidedLean4Prover` + DUNE Evidence DAG Caching on `LeanBench-30`
     across `381M` & `1.054B` (BF16 & FWSP-Calibrated Mixed-E8)
  2. FWSP-Calibrated Mixed-E8 Checkpoints (`144.01 MiB` & `379.51 MiB`) on `Python-15`, `HumanEval-164`,
     `Sparse-MoE CUDAGraph`, `SpectralMonitor`, & Coupled-8D Gosset E8 Parity
"""

import glob
import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import torch

from imf.code_bpe_tokenizer import CodeBPETokenizer
from imf.cognitive_state_store import CognitiveStateStore
from imf.lean4_interactive_prover import CompilerGuidedLean4Prover
from imf.nextgen_polytope_lm import IMFNextGenPolytopeLM
from scripts.eval_all_8_upgrades import eval_python_suite, verify_checkpoint_8d_e8_parity
from scripts.eval_wave2_humaneval_gsm8k_1b import eval_humaneval_164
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

    out_path = Path("benchmark_results/wave6_fwsp_prover_eval.json")
    report: dict = json.loads(out_path.read_text(encoding="utf-8")) if out_path.exists() else {}

    def _save() -> None:
        out_path.write_text(json.dumps(report, indent=2) + "\n")

    with tempfile.TemporaryDirectory() as tmpd:
        dune_db = CognitiveStateStore(db_path=str(Path(tmpd) / "wave6_lean_dune.db"))

        # 1. 381M BF16 Retrieval-Augmented LeanBench-30 + DUNE Proof Registration
        if "prover_381m_bf16" not in report:
            print("[1/4] Evaluating 381M BF16 Retrieval-Augmented LeanBench-30 + DUNE...", flush=True)
            m381 = IMFNextGenPolytopeLM.from_imf_checkpoint("checkpoints/imf_nextgen_clutch_768d_wave5_sft.imf", device=device)
            p381 = CompilerGuidedLean4Prover(m381, tok, device)
            res = p381.prove_benchmark(bench30, n_model_rollouts=4, repair_rounds=1, include_portfolio=True, dune_store=dune_db)
            valid_derived = dune_db.get_valid_memories(kind="DERIVED")
            report["prover_381m_bf16"] = {**res, "dune_valid_proof_nodes": len(valid_derived)}
            _save()
            print("[1/4 DONE]", report["prover_381m_bf16"], flush=True)
            del m381
            torch.cuda.empty_cache()

        # 2. 381M FWSP-Calibrated Mixed-E8 (`144.01 MiB` VRAM)
        if "fwsp_381m_mixed_e8_pair" not in report:
            print("[2/4] Evaluating 381M FWSP Mixed-E8 + 15.28M Sparse-MoE CUDAGraph...", flush=True)
            mem0 = torch.cuda.memory_allocated()
            t381 = IMFNextGenPolytopeLM.from_imf_checkpoint("checkpoints/imf_nextgen_clutch_768d_wave5_fwsp_mixed_e8.imf", device=device)
            v_t = (torch.cuda.memory_allocated() - mem0) / (1024 * 1024)
            mem_d = torch.cuda.memory_allocated()
            d381 = IMFNextGenPolytopeLM.from_imf_checkpoint("checkpoints/imf_symplectic_drafter_15m_mixed_e8.imf", device=device)
            v_d = (torch.cuda.memory_allocated() - mem_d) / (1024 * 1024)
            p381_e8 = CompilerGuidedLean4Prover(t381, tok, device)
            report["fwsp_381m_mixed_e8_pair"] = {
                "dual_vram_mib": round(v_t + v_d, 2),
                **benchmark_cudagraph_coprocessor(t381, d381, tok, device),
                **p381_e8.prove_benchmark(bench30, n_model_rollouts=4, repair_rounds=1, include_portfolio=True),
                "python15_greedy": eval_python_suite(t381, tok, device, drafter=d381, best_of_n=1),
                "python15_pass_at_4": eval_python_suite(t381, tok, device, drafter=d381, best_of_n=4),
                **eval_humaneval_164(t381, tok, device, n_samples=4),
                "spectral_pca_pooled": pooled_pca_audit(t381, pca_batches, th768),
                **verify_checkpoint_8d_e8_parity("checkpoints/imf_nextgen_clutch_768d_wave5_fwsp_mixed_e8.imf"),
            }
            _save()
            print("[2/4 DONE]", json.dumps(report["fwsp_381m_mixed_e8_pair"]), flush=True)
            del t381, d381
            torch.cuda.empty_cache()

        # 3. 1.054B BF16 Retrieval-Augmented LeanBench-30
        if "prover_1b_bf16" not in report:
            print("[3/4] Evaluating 1.054B BF16 Retrieval-Augmented LeanBench-30...", flush=True)
            m1b = IMFNextGenPolytopeLM.from_imf_checkpoint("checkpoints/imf_nextgen_clutch_1b_wave5_sft.imf", device=device)
            p1b = CompilerGuidedLean4Prover(m1b, tok, device)
            report["prover_1b_bf16"] = p1b.prove_benchmark(bench30, n_model_rollouts=4, repair_rounds=1, include_portfolio=True)
            _save()
            print("[3/4 DONE]", report["prover_1b_bf16"], flush=True)
            del m1b
            torch.cuda.empty_cache()

        # 4. 1.054B FWSP-Calibrated Mixed-E8 (`379.51 MiB` VRAM)
        if "fwsp_1b_mixed_e8_coprocessor" not in report:
            print("[4/4] Evaluating 1.054B FWSP Mixed-E8 + Wave-5-Matched 15.28M Sparse-MoE CUDAGraph...", flush=True)
            mem1 = torch.cuda.memory_allocated()
            t1b = IMFNextGenPolytopeLM.from_imf_checkpoint("checkpoints/imf_nextgen_clutch_1b_wave5_fwsp_mixed_e8.imf", device=device)
            v1 = (torch.cuda.memory_allocated() - mem1) / (1024 * 1024)
            mem_d1 = torch.cuda.memory_allocated()
            d1b = IMFNextGenPolytopeLM.from_imf_checkpoint("checkpoints/imf_symplectic_drafter_15m_1b_wave5_mixed_e8.imf", device=device)
            vd1 = (torch.cuda.memory_allocated() - mem_d1) / (1024 * 1024)
            p1b_e8 = CompilerGuidedLean4Prover(t1b, tok, device)
            report["fwsp_1b_mixed_e8_coprocessor"] = {
                "dual_coprocessor_vram_mib": round(v1 + vd1, 2),
                **benchmark_cudagraph_coprocessor(t1b, d1b, tok, device),
                **p1b_e8.prove_benchmark(bench30, n_model_rollouts=4, repair_rounds=1, include_portfolio=True),
                "python15_greedy": eval_python_suite(t1b, tok, device, drafter=d1b, best_of_n=1),
                "python15_pass_at_4": eval_python_suite(t1b, tok, device, drafter=d1b, best_of_n=4),
                **eval_humaneval_164(t1b, tok, device, n_samples=4),
                "spectral_pca_pooled": pooled_pca_audit(t1b, pca_batches, th1280),
                **verify_checkpoint_8d_e8_parity("checkpoints/imf_nextgen_clutch_1b_wave5_fwsp_mixed_e8.imf"),
            }
            _save()

    print(json.dumps(report, indent=2), flush=True)


if __name__ == "__main__":
    main()
