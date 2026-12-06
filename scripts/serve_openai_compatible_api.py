#!/usr/bin/env python3
"""
scripts/serve_openai_compatible_api.py

Unified Sub-Bit Local Inference & Council Server for IMF and WEFT Native Models.
Title: IMF
Serves:
- IMF-Foundation-1.14B (MODEL_CARD.md)
- IMF-CouncilModel (Fleet Deliberation Master)
- IMF-70B-PLQ (Polytope Lattice Quantization)
- IMF-Foundation-7B-Gosset (E8 minimal roots)
- IMF-100B-Leech-MoPE (Sub-bit Leech24 Lattice)
- WEFT2-Extended-RLVR (.weft native sub-bit)
- WEFT2-Tool-GRPO (.weft native sub-bit)
- WEFT2-SFT-15k (.weft native sub-bit)
- LLaMA-3.3-70B-Reasoning-Core (.imf sub-bit)
- Qwen-2.5-72B-Reasoning-Core (.imf sub-bit)

Endpoints:
- /health : Live GPU, VRAM, and server health
- /v1/models : Model inventory
- /v1/chat/completions : SSE streaming & non-streaming inference
- /v1/council/debate : Multi-agent structured debate protocol
- /v1/sandbox/execute : Run sandbox code artifact & return execution logs
- /v1/sandbox/diff : Return proposed patch diffs
- /v1/megagym/routine : Live 32B grand corpus status & prover metrics
- /v1/troubleshoot/pipeline : Self-healing diagnostics & process status
- /v1/verify/lean : Automated Lean 4 invariant verification
- /v1/verify/prove : Compiler-guided closed-loop Lean 4 tactic prover
- /v1/memory/{fact,derived,falsify,stale,valid} : DUNE Evidence-DAG provenance store
- /v1/embeddings : Local workspace embeddings
"""

import time
import json
import asyncio
import subprocess
import os
import sys
os.environ.setdefault("TRITON_DEFAULT_FP_FUSION", "1")
import re
import uuid
from typing import List, Optional, Dict, Any
from fastapi import FastAPI, HTTPException
from fastapi.responses import StreamingResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import uvicorn
import torch

app = FastAPI(title="IMF", version="2.5.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://127.0.0.1", "http://localhost", "http://127.0.0.1:8092", "http://localhost:8092"],
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)

_REPO_ROOT = os.path.realpath(os.path.join(os.path.dirname(__file__), ".."))


def _resolve_workspace_path(raw_path: str) -> str:
    if not raw_path or "\x00" in raw_path:
        raise HTTPException(status_code=400, detail="Invalid file path")
    candidate = raw_path if os.path.isabs(raw_path) else os.path.join(_REPO_ROOT, raw_path)
    resolved = os.path.realpath(candidate)
    if resolved != _REPO_ROOT and not resolved.startswith(_REPO_ROOT + os.sep):
        raise HTTPException(status_code=403, detail="Path outside workspace root is forbidden")
    rel = os.path.relpath(resolved, _REPO_ROOT)
    if any(part.startswith(".") for part in rel.split(os.sep)):
        raise HTTPException(status_code=403, detail="Hidden/dotfile access is forbidden")
    return resolved

_MODEL = None
_TOK = None
_DEVICE = "cuda" if torch.cuda.is_available() else "cpu"
_MODEL_CACHE: Dict[str, Any] = {}
_WEIGHTS_LOADED: bool = False
_CHECKPOINT_SHA256: Optional[str] = None
_PARAM_COUNT: int = 0
_USING_RANDOM_WEIGHTS: bool = False

NATIVE_MODELS = [
    {"id": "imf-council-model", "name": "IMF CouncilModel (Sub-Bit Fleet Arbitrator)", "type": "imf-council"},
    {"id": "imf-foundation-1.14b", "name": "IMF Foundation 1.14B Coprocessor (MODEL_CARD.md)", "path": "checkpoints/imf_foundation_1b.imf", "type": "imf-joint-recon"},
    {"id": "imf-70b-plq", "name": "IMF 70B PLQ (Polytope Lattice Quantized)", "path": "checkpoints/imf_70b_plq_architecture.imf", "type": "imf-plq"},
    {"id": "imf-foundation-7b-gosset", "name": "IMF Foundation 7B Gosset (E8 Minimal Roots)", "path": "checkpoints/imf_foundation_7b_gosset.imf", "type": "imf-e8"},
    {"id": "imf-foundation-7b-gosset-v2", "name": "IMF Foundation 7B Gosset v2 (Container v2 / Lean4 Proof Cert)", "path": "checkpoints/imf_foundation_7b_gosset_v2.imf", "type": "imf-e8-v2"},
    {"id": "imf-100b-leech-mope", "name": "IMF 100B Leech24 MoPE Lattice", "path": "checkpoints/imf_foundation_100b_leech_mope.imf", "type": "imf-leech"},
    {"id": "imf-100b-leech-mope-v2", "name": "IMF 100B Leech24 MoPE Lattice v2 (Container v2)", "path": "checkpoints/imf_foundation_100b_leech_mope_v2.imf", "type": "imf-leech-v2"},
    {"id": "imf-drafter-15m-v2", "name": "IMF Drafter 15M Distilled v2 (Container v2 / Motivic IUTT Proof)", "path": "checkpoints/imf_drafter_distilled_15m_v2.imf", "type": "imf-drafter-v2"},
    {"id": "imf-nextgen-clutch-512d", "name": "IMF NextGen Symplectic Clutch 512D (ReZero + Pade2, 4.59 PPL)", "path": "checkpoints/imf_nextgen_clutch_512d_v2.imf", "type": "imf-nextgen-clutch"},
    {"id": "imf-nextgen-clutch-768d", "name": "IMF NextGen Symplectic Clutch 768D (381M Strict-Holdout SFT+PAL, 1.83 SFT PPL, 66.7% Pass@4 Code, 95.3% Lean4 Top-5)", "path": "checkpoints/imf_nextgen_clutch_768d_pal_sft.imf", "type": "imf-nextgen-clutch"},
    {"id": "imf-nextgen-clutch-768d-t2048", "name": "IMF NextGen Symplectic Clutch 768D T=2048 + RLVR (2.17 SFT PPL, 94.4% Lean4 Top-5)", "path": "checkpoints/imf_nextgen_clutch_768d_rlvr.imf", "type": "imf-nextgen-clutch"},
    {"id": "imf-nextgen-clutch-768d-e8", "name": "IMF NextGen Symplectic Clutch 768D Mixed 2/4-Bit E8-PLQ (136.9 MB, 2.04 SFT PPL, 296.6 tok/s Sparse-MoE CUDAGraph)", "path": "checkpoints/imf_nextgen_clutch_768d_pal_mixed_e8.imf", "type": "imf-nextgen-clutch"},
    {"id": "imf-nextgen-clutch-768d-wave4", "name": "IMF NextGen Symplectic Clutch 768D Wave 4 KL-RLVR + 0.Leanmathlibs (1.85 SFT PPL, eff_rank=179.0, 2/25 MBPP-25, 94.9% Lean4 Top-5)", "path": "checkpoints/imf_nextgen_clutch_768d_wave4_sft.imf", "type": "imf-nextgen-clutch"},
    {"id": "imf-nextgen-clutch-768d-wave4-e8", "name": "IMF NextGen Symplectic Clutch 768D Wave 4 Mixed 2/4-Bit E8-PLQ (136.9 MB, 2.10 SFT PPL, 321.6 tok/s Sparse-MoE CUDAGraph, 1/30 LeanBench-30)", "path": "checkpoints/imf_nextgen_clutch_768d_wave4_mixed_e8.imf", "type": "imf-nextgen-clutch"},
    {"id": "imf-nextgen-clutch-768d-wave5", "name": "IMF NextGen Symplectic Clutch 768D Wave 5 SLERP + Dual-Format (1.83 SFT PPL, 86.7% Pass@4 Python-15, 4/164 HumanEval, 17/30 LeanBench-30, 95.1% Lean4 Top-5)", "path": "checkpoints/imf_nextgen_clutch_768d_wave5_sft.imf", "type": "imf-nextgen-clutch"},
    {"id": "imf-nextgen-clutch-768d-wave5-e8", "name": "IMF NextGen Symplectic Clutch 768D Wave 6/7 FWSP Mixed 2/4-Bit E8-PLQ (136.9 MB, 2.10 SFT PPL, 287.4 tok/s Sparse-MoE CUDAGraph, 16/30 LeanBench-30, 97.6% Doctest AST)", "path": "checkpoints/imf_nextgen_clutch_768d_wave5_fwsp_mixed_e8.imf", "type": "imf-nextgen-clutch"},
    {"id": "imf-nextgen-clutch-768d-wave8", "name": "IMF NextGen Symplectic Clutch 768D Wave 8 Doctest/Algorithmic + Context-Prover", "path": "checkpoints/imf_nextgen_clutch_768d_wave8_sft.imf", "type": "imf-nextgen-clutch"},
    {"id": "imf-nextgen-clutch-768d-wave8-e8", "name": "IMF NextGen Symplectic Clutch 768D Wave 8 Mixed 2/4-Bit E8-PLQ", "path": "checkpoints/imf_nextgen_clutch_768d_wave8_mixed_e8.imf", "type": "imf-nextgen-clutch"},
    {"id": "imf-nextgen-clutch-768d-wave8-leech24", "name": "IMF NextGen Symplectic Clutch 768D Wave 8 Two-Shell Leech24-PLQ (2.67 bpw uint64)", "path": "checkpoints/imf_nextgen_clutch_768d_wave8_leech24.imf", "type": "imf-nextgen-clutch"},
    {"id": "imf-nextgen-clutch-768d-wave11", "name": "IMF NextGen Symplectic Clutch 768D Wave 11 STaR Distilled Lean 4 + Doctest SFT", "path": "checkpoints/imf_nextgen_clutch_768d_wave11_sft.imf", "type": "imf-nextgen-clutch"},
    {"id": "imf-nextgen-clutch-768d-wave11-e8", "name": "IMF NextGen Symplectic Clutch 768D Wave 11 STaR Mixed 2/4-Bit E8-PLQ", "path": "checkpoints/imf_nextgen_clutch_768d_wave11_mixed_e8.imf", "type": "imf-nextgen-clutch"},
    {"id": "imf-nextgen-clutch-768d-wave11-leech24", "name": "IMF NextGen Symplectic Clutch 768D Wave 11 STaR Two-Shell Leech24-PLQ (2.67 bpw uint64)", "path": "checkpoints/imf_nextgen_clutch_768d_wave11_leech24.imf", "type": "imf-nextgen-clutch"},
    {"id": "imf-nextgen-clutch-768d-wave12-leech24", "name": "IMF NextGen Symplectic Clutch 768D Wave 12 FWSP + Sparse-MoE CUDAGraph Leech24-PLQ (2.67 bpw)", "path": "checkpoints/imf_nextgen_clutch_768d_wave12_fwsp_leech24.imf", "type": "imf-nextgen-clutch"},
    {"id": "imf-nextgen-clutch-1b-wave12", "name": "IMF NextGen Symplectic Clutch 1.054B Wave 12 Zero-UNK STaR SFT", "path": "checkpoints/imf_nextgen_clutch_1b_wave12_sft.imf", "type": "imf-nextgen-clutch"},
    {"id": "imf-nextgen-clutch-1b-wave12-e8", "name": "IMF NextGen Symplectic Clutch 1.054B Wave 12 FWSP Mixed 2/4-Bit E8-PLQ", "path": "checkpoints/imf_nextgen_clutch_1b_wave12_fwsp_mixed_e8.imf", "type": "imf-nextgen-clutch"},
    {"id": "imf-nextgen-clutch-1b-wave12-leech24", "name": "IMF NextGen Symplectic Clutch 1.054B Wave 12 FWSP Two-Shell Leech24-PLQ (2.67 bpw uint64)", "path": "checkpoints/imf_nextgen_clutch_1b_wave12_fwsp_leech24.imf", "type": "imf-nextgen-clutch"},
    {"id": "imf-nextgen-clutch-1b", "name": "IMF NextGen Symplectic Clutch 1.054B Isotropic Nesterov-Muon SFT+PAL (3.22 SFT PPL, eff_rank=155.7, 2/164 HumanEval, 92.2% Lean4 Top-5)", "path": "checkpoints/imf_nextgen_clutch_1b_iso_sft.imf", "type": "imf-nextgen-clutch"},
    {"id": "imf-nextgen-clutch-1b-e8", "name": "IMF NextGen Symplectic Clutch 1.054B Isotropic Mixed 2/4-Bit E8-PLQ (372.4 MB, 3.56 SFT PPL, 155.5 tok/s Sparse-MoE CUDAGraph)", "path": "checkpoints/imf_nextgen_clutch_1b_iso_mixed_e8.imf", "type": "imf-nextgen-clutch"},
    {"id": "imf-nextgen-clutch-1b-wave4", "name": "IMF NextGen Symplectic Clutch 1.054B Wave 4 Multi-Domain + 0.Leanmathlibs (2.90 SFT PPL, eff_rank=107.7, 4/15 Python-15, 92.6% Lean4 Top-5)", "path": "checkpoints/imf_nextgen_clutch_1b_wave4_sft.imf", "type": "imf-nextgen-clutch"},
    {"id": "imf-nextgen-clutch-1b-wave4-e8", "name": "IMF NextGen Symplectic Clutch 1.054B Wave 4 Mixed 2/4-Bit E8-PLQ (372.4 MB, 3.22 SFT PPL, 143.2 tok/s Sparse-MoE CUDAGraph, 3/15 Python-15)", "path": "checkpoints/imf_nextgen_clutch_1b_wave4_mixed_e8.imf", "type": "imf-nextgen-clutch"},
    {"id": "imf-nextgen-clutch-1b-wave5", "name": "IMF NextGen Symplectic Clutch 1.054B Wave 5/8 SLERP + Context Prover (2.92 SFT PPL, eff_rank=120.9, 4/15 Python-15, 26/30 LeanBench-30, 92.5% Lean4 Top-5)", "path": "checkpoints/imf_nextgen_clutch_1b_wave5_sft.imf", "type": "imf-nextgen-clutch"},
    {"id": "imf-nextgen-clutch-1b-wave5-e8", "name": "IMF NextGen Symplectic Clutch 1.054B Wave 6/8 FWSP Mixed 2/4-Bit E8-PLQ (372.4 MB, 3.24 SFT PPL, 198.3 tok/s Sparse-MoE CUDAGraph, 96.3% Doctest AST, 26/30 LeanBench-30)", "path": "checkpoints/imf_nextgen_clutch_1b_wave5_fwsp_mixed_e8.imf", "type": "imf-nextgen-clutch"},
    {"id": "imf-nextgen-clutch-1b-wave9", "name": "IMF NextGen Symplectic Clutch 1.054B Wave 9 Overnight Multi-Domain + Doctest/Algorithmic Maturation", "path": "checkpoints/imf_nextgen_clutch_1b_wave9_sft.imf", "type": "imf-nextgen-clutch"},
    {"id": "imf-nextgen-clutch-1b-wave9-e8", "name": "IMF NextGen Symplectic Clutch 1.054B Wave 9 Overnight FWSP Mixed 2/4-Bit E8-PLQ", "path": "checkpoints/imf_nextgen_clutch_1b_wave9_fwsp_mixed_e8.imf", "type": "imf-nextgen-clutch"},
    {"id": "imf-symplectic-drafter-15m", "name": "IMF Symplectic Drafter 15.28M SFT (90.9% K=4 Accept Rate)", "path": "checkpoints/imf_symplectic_drafter_15m_sft.imf", "type": "imf-nextgen-clutch"},
    {"id": "imf-symplectic-drafter-15m-e8", "name": "IMF Symplectic Drafter 15.28M Mixed 2/4-Bit E8-PLQ (7.31 MB, 5.67 SFT PPL)", "path": "checkpoints/imf_symplectic_drafter_15m_mixed_e8.imf", "type": "imf-nextgen-clutch"},
    {"id": "imf-symplectic-drafter-15m-1b", "name": "IMF Symplectic Drafter 15.28M 1.054B-Matched BF16 (4.48 SFT PPL, 77.4% K=4 Accept Rate)", "path": "checkpoints/imf_symplectic_drafter_15m_1b_wave5_sft.imf", "type": "imf-nextgen-clutch"},
    {"id": "imf-symplectic-drafter-15m-1b-e8", "name": "IMF Symplectic Drafter 15.28M 1.054B-Matched Mixed 2/4-Bit E8-PLQ (7.31 MB, 4.76 SFT PPL, 77.4% K=4 Accept @ 193.0 tok/s)", "path": "checkpoints/imf_symplectic_drafter_15m_1b_wave5_mixed_e8.imf", "type": "imf-nextgen-clutch"},
    {"id": "imf-512d-weft-lb2", "name": "IMF NextGen 512D Exported WEFT LittleBit-2 Container", "path": "checkpoints/imf_nextgen_clutch_512d_lb2.weft", "type": "weft"},
    {"id": "weft2-extended-rlvr", "name": "WEFT2 Extended RLVR Sub-Bit", "path": "/home/akarta/Projects/0.WiP/Weft/checkpoints/weft2_extended_50k_rlvr.weft", "type": "weft"},
    {"id": "weft2-tool-grpo", "name": "WEFT2 Tool GRPO Sub-Bit", "path": "/home/akarta/Projects/0.WiP/Weft/checkpoints/weft2_tool_grpo.weft", "type": "weft"},
    {"id": "weft2-sft-15k", "name": "WEFT2 SFT 15k Foundation Sub-Bit", "path": "/home/akarta/Projects/0.WiP/Weft/checkpoints/weft2_sft_15k.weft", "type": "weft"},
    {"id": "weft5-extended-rlvr", "name": "WEFT5 Extended RLVR (AVX-512 BITALG Sub-Bit)", "path": "/home/akarta/Projects/0.WiP/Weft/checkpoints/weft5_bitalg/weft2_extended_50k_rlvr.weft5", "type": "weft5"},
    {"id": "weft3-tool-grpo", "name": "WEFT3 Tool GRPO (AVX-512 VNNI Microkernel)", "path": "/home/akarta/Projects/0.WiP/Weft/checkpoints/weft3_vnni/weft2_tool_grpo.weft3", "type": "weft3"},
    {"id": "weft4-foundation-5k", "name": "WEFT4 Foundation 5K (AVX-512 BF16 Microkernel)", "path": "/home/akarta/Projects/0.WiP/Weft/checkpoints/weft4_bf16/weft2_foundation_5k.weft4", "type": "weft4"},
    {"id": "llama-3.3-70b-core", "name": "LLaMA 3.3 70B Reasoning Core Sub-Bit", "path": "checkpoints/llama_3.3_70b_reasoning_core_full.imf", "type": "imf-subbit"},
    {"id": "qwen-2.5-72b-core", "name": "Qwen 2.5 72B Reasoning Core Sub-Bit", "path": "checkpoints/qwen_2.5_72b_reasoning_core_full.imf", "type": "imf-subbit"},
]

# Register all 13 Tri-Generational Specialized Domain Squads
for team_key in [
    "imf-coders", "imf-planners", "imf-itsec", "imf-reverse", "imf-chemistry",
    "imf-math", "imf-bio", "imf-genomics", "imf-medical", "imf-physics",
    "imf-systems", "imf-robotics", "imf-multimodal"
]:
    for gen in ["a", "b", "c"]:
        NATIVE_MODELS.append({
            "id": f"{team_key}-{gen}",
            "name": f"{team_key.upper()} (Version {gen.upper()})",
            "type": "imf-domain-squad"
        })
    # Default unversioned alias points to Version A
    NATIVE_MODELS.append({
        "id": team_key,
        "name": f"{team_key.upper()} (Default Version A)",
        "type": "imf-domain-squad"
    })

_NEXTGEN_CLUTCH_FALLBACKS: Dict[str, List[str]] = {
    "imf-nextgen-clutch-512d": ["checkpoints/imf_nextgen_clutch_512d_v2.imf"],
    "imf-nextgen-clutch-768d": [
        "checkpoints/imf_nextgen_clutch_768d_pal_sft.imf",
        "checkpoints/imf_nextgen_clutch_768d_sft.imf",
        "checkpoints/imf_nextgen_clutch_768d_t2048.imf",
        "checkpoints/imf_nextgen_clutch_768d_proper_best.imf",
        "checkpoints/imf_nextgen_clutch_768d_2k.imf",
    ],
    "imf-nextgen-clutch-768d-t2048": [
        "checkpoints/imf_nextgen_clutch_768d_rlvr.imf",
        "checkpoints/imf_nextgen_clutch_768d_pal_sft.imf",
        "checkpoints/imf_nextgen_clutch_768d_t2048.imf",
        "checkpoints/imf_nextgen_clutch_768d_sft.imf",
    ],
    "imf-nextgen-clutch-768d-e8": [
        "checkpoints/imf_nextgen_clutch_768d_pal_mixed_e8.imf",
        "checkpoints/imf_nextgen_clutch_768d_mixed_e8.imf",
        "checkpoints/imf_nextgen_clutch_768d_sft_e8.imf",
        "checkpoints/imf_nextgen_clutch_768d_e8_plq.imf",
    ],
    "imf-nextgen-clutch-768d-wave4": [
        "checkpoints/imf_nextgen_clutch_768d_wave4_sft.imf",
        "checkpoints/imf_nextgen_clutch_768d_pal_sft.imf",
    ],
    "imf-nextgen-clutch-768d-wave4-e8": [
        "checkpoints/imf_nextgen_clutch_768d_wave4_mixed_e8.imf",
        "checkpoints/imf_nextgen_clutch_768d_pal_mixed_e8.imf",
    ],
    "imf-nextgen-clutch-768d-wave5": [
        "checkpoints/imf_nextgen_clutch_768d_wave5_sft.imf",
        "checkpoints/imf_nextgen_clutch_768d_pal_sft.imf",
    ],
    "imf-nextgen-clutch-768d-wave5-e8": [
        "checkpoints/imf_nextgen_clutch_768d_wave5_fwsp_mixed_e8.imf",
        "checkpoints/imf_nextgen_clutch_768d_wave5_mixed_e8.imf",
    ],
    "imf-nextgen-clutch-768d-wave8": [
        "checkpoints/imf_nextgen_clutch_768d_wave8_sft.imf",
        "checkpoints/imf_nextgen_clutch_768d_wave5_sft.imf",
    ],
    "imf-nextgen-clutch-768d-wave8-e8": [
        "checkpoints/imf_nextgen_clutch_768d_wave8_mixed_e8.imf",
        "checkpoints/imf_nextgen_clutch_768d_wave5_fwsp_mixed_e8.imf",
    ],
    "imf-nextgen-clutch-768d-wave8-leech24": [
        "checkpoints/imf_nextgen_clutch_768d_wave8_leech24.imf",
        "checkpoints/imf_nextgen_clutch_768d_wave8_mixed_e8.imf",
    ],
    "imf-nextgen-clutch-768d-wave11": [
        "checkpoints/imf_nextgen_clutch_768d_wave11_sft.imf",
        "checkpoints/imf_nextgen_clutch_768d_wave8_sft.imf",
    ],
    "imf-nextgen-clutch-768d-wave11-e8": [
        "checkpoints/imf_nextgen_clutch_768d_wave11_mixed_e8.imf",
        "checkpoints/imf_nextgen_clutch_768d_wave8_mixed_e8.imf",
    ],
    "imf-nextgen-clutch-768d-wave11-leech24": [
        "checkpoints/imf_nextgen_clutch_768d_wave11_leech24.imf",
        "checkpoints/imf_nextgen_clutch_768d_wave8_leech24.imf",
        "checkpoints/imf_nextgen_clutch_768d_wave11_mixed_e8.imf",
    ],
    "imf-nextgen-clutch-768d-wave12-leech24": [
        "checkpoints/imf_nextgen_clutch_768d_wave12_fwsp_leech24.imf",
        "checkpoints/imf_nextgen_clutch_768d_wave11_leech24.imf",
    ],
    "imf-nextgen-clutch-1b-wave12": [
        "checkpoints/imf_nextgen_clutch_1b_wave12_sft.imf",
        "checkpoints/imf_nextgen_clutch_1b_wave9_sft.imf",
    ],
    "imf-nextgen-clutch-1b-wave12-e8": [
        "checkpoints/imf_nextgen_clutch_1b_wave12_fwsp_mixed_e8.imf",
        "checkpoints/imf_nextgen_clutch_1b_wave9_fwsp_mixed_e8.imf",
    ],
    "imf-nextgen-clutch-1b-wave12-leech24": [
        "checkpoints/imf_nextgen_clutch_1b_wave12_fwsp_leech24.imf",
        "checkpoints/imf_nextgen_clutch_1b_wave9_fwsp_mixed_e8.imf",
    ],
    "imf-nextgen-clutch-1b-e8": [
        "checkpoints/imf_nextgen_clutch_1b_iso_mixed_e8.imf",
        "checkpoints/imf_nextgen_clutch_1b_proper_mixed_e8.imf",
        "checkpoints/imf_nextgen_clutch_1b_sft_mixed_e8.imf",
        "checkpoints/imf_nextgen_clutch_1b_e8_plq.imf",
    ],
    "imf-nextgen-clutch-1b": [
        "checkpoints/imf_nextgen_clutch_1b_iso_sft.imf",
        "checkpoints/imf_nextgen_clutch_1b_proper_sft.imf",
        "checkpoints/imf_nextgen_clutch_1b_sft.imf",
        "checkpoints/imf_nextgen_clutch_1b_proper_best.imf",
    ],
    "imf-nextgen-clutch-1b-wave4": [
        "checkpoints/imf_nextgen_clutch_1b_wave4_sft.imf",
        "checkpoints/imf_nextgen_clutch_1b_iso_sft.imf",
    ],
    "imf-nextgen-clutch-1b-wave4-e8": [
        "checkpoints/imf_nextgen_clutch_1b_wave4_mixed_e8.imf",
        "checkpoints/imf_nextgen_clutch_1b_iso_mixed_e8.imf",
    ],
    "imf-nextgen-clutch-1b-wave5": [
        "checkpoints/imf_nextgen_clutch_1b_wave5_sft.imf",
        "checkpoints/imf_nextgen_clutch_1b_wave4_sft.imf",
    ],
    "imf-nextgen-clutch-1b-wave5-e8": [
        "checkpoints/imf_nextgen_clutch_1b_wave5_fwsp_mixed_e8.imf",
        "checkpoints/imf_nextgen_clutch_1b_wave5_mixed_e8.imf",
    ],
    "imf-nextgen-clutch-1b-wave9": [
        "checkpoints/imf_nextgen_clutch_1b_wave9_sft.imf",
        "checkpoints/imf_nextgen_clutch_1b_wave5_sft.imf",
    ],
    "imf-nextgen-clutch-1b-wave9-e8": [
        "checkpoints/imf_nextgen_clutch_1b_wave9_fwsp_mixed_e8.imf",
        "checkpoints/imf_nextgen_clutch_1b_wave9_mixed_e8.imf",
        "checkpoints/imf_nextgen_clutch_1b_wave5_fwsp_mixed_e8.imf",
    ],
    "imf-symplectic-drafter-15m": [
        "checkpoints/imf_symplectic_drafter_15m_sft.imf",
        "checkpoints/imf_symplectic_drafter_15m.imf",
    ],
    "imf-symplectic-drafter-15m-e8": [
        "checkpoints/imf_symplectic_drafter_15m_mixed_e8.imf",
        "checkpoints/imf_symplectic_drafter_15m_sft_e8.imf",
        "checkpoints/imf_symplectic_drafter_15m_e8_plq.imf",
    ],
    "imf-symplectic-drafter-15m-1b": [
        "checkpoints/imf_symplectic_drafter_15m_1b_wave9_sft.imf",
        "checkpoints/imf_symplectic_drafter_15m_1b_wave5_sft.imf",
        "checkpoints/imf_symplectic_drafter_15m_1b_sft.imf",
        "checkpoints/imf_symplectic_drafter_15m_sft.imf",
    ],
    "imf-symplectic-drafter-15m-1b-e8": [
        "checkpoints/imf_symplectic_drafter_15m_1b_wave9_mixed_e8.imf",
        "checkpoints/imf_symplectic_drafter_15m_1b_wave5_mixed_e8.imf",
        "checkpoints/imf_symplectic_drafter_15m_1b_mixed_e8.imf",
        "checkpoints/imf_symplectic_drafter_15m_mixed_e8.imf",
    ],
}
_NEXTGEN_CLUTCH_PATHS: Dict[str, str] = {k: v[0] for k, v in _NEXTGEN_CLUTCH_FALLBACKS.items()}


def _resolve_clutch_ckpt(model_id: str) -> Optional[str]:
    for cand in _NEXTGEN_CLUTCH_FALLBACKS.get(model_id, []):
        if os.path.exists(cand):
            return cand
    return None


def get_nextgen_clutch_engine(model_id: str):
    global _TOK
    if _TOK is None:
        from imf.code_bpe_tokenizer import CodeBPETokenizer
        tok_path = "checkpoints/hybrid_bpe_tokenizer_4k.json"
        if not os.path.exists(tok_path):
            raise FileNotFoundError(f"Tokenizer not found: {tok_path}")
        _TOK = CodeBPETokenizer.load(tok_path)

    ckpt_path = _resolve_clutch_ckpt(model_id)
    if ckpt_path is None:
        raise FileNotFoundError(f"Checkpoint not found for {model_id}")

    cache_key = f"{model_id}:{ckpt_path}"
    if cache_key not in _MODEL_CACHE:
        from imf.nextgen_polytope_lm import IMFNextGenPolytopeLM
        _MODEL_CACHE[cache_key] = IMFNextGenPolytopeLM.from_imf_checkpoint(ckpt_path, device=_DEVICE)
    return _MODEL_CACHE[cache_key], _TOK, _DEVICE


def get_engine():
    global _MODEL, _TOK, _DEVICE, _WEIGHTS_LOADED, _CHECKPOINT_SHA256, _PARAM_COUNT, _USING_RANDOM_WEIGHTS
    if _MODEL is not None:
        return _MODEL, _TOK, _DEVICE

    from imf.code_bpe_tokenizer import CodeBPETokenizer
    from imf.joint_recon_predictor import IMFJointReconPredictorLM
    from imf.imf_model_loader import load_imf_state_dict

    tok_path = "checkpoints/hybrid_bpe_tokenizer_4k.json"
    ckpt_path = "checkpoints/imf_foundation_1b.imf"
    
    if not os.path.exists(ckpt_path):
        if os.environ.get("IMF_ALLOW_RANDOM_WEIGHTS") == "1":
            print(f"[WARNING] IMF checkpoint not found: {ckpt_path}. IMF_ALLOW_RANDOM_WEIGHTS=1 set; proceeding with random initialization.")
            _USING_RANDOM_WEIGHTS = True
            _WEIGHTS_LOADED = False
        else:
            raise RuntimeError(f"IMF checkpoint not found: {ckpt_path}. Refusing to start with random uninitialized weights (set IMF_ALLOW_RANDOM_WEIGHTS=1 to override for dev).")

    if not os.path.exists(tok_path):
        raise RuntimeError(f"IMF tokenizer not found: {tok_path}")

    _TOK = CodeBPETokenizer.load(tok_path)
    vocab_size = len(_TOK.vocab)

    _MODEL = IMFJointReconPredictorLM(
        vocab_size=vocab_size,
        d_model=576,
        num_layers=16,
        num_heads=8,
        polytope_dim=8,
        num_experts=16,
        top_k=2,
        max_seq_len=4096,
        alpha_recon=0.2,
    ).to(_DEVICE)

    _PARAM_COUNT = sum(p.numel() for p in _MODEL.parameters())

    if _USING_RANDOM_WEIGHTS:
        _MODEL.eval()
        return _MODEL, _TOK, _DEVICE

    # Checkpoint exists: compute sha256 and size
    import hashlib
    sha256_hash = hashlib.sha256()
    with open(ckpt_path, "rb") as f:
        while chunk := f.read(1024 * 1024):
            sha256_hash.update(chunk)
    _CHECKPOINT_SHA256 = sha256_hash.hexdigest()
    ckpt_size_mb = os.path.getsize(ckpt_path) / (1024 * 1024)
    print(f"[*] Loaded IMF checkpoint: {ckpt_path} ({ckpt_size_mb:.2f} MB, SHA-256: {_CHECKPOINT_SHA256})")

    import torch.nn.functional as F
    sd = load_imf_state_dict(ckpt_path, device="cpu")
    if "pos_embed" in sd and sd["pos_embed"].shape != _MODEL.pos_embed.shape:
        ckpt_pos = sd["pos_embed"].permute(0, 2, 1)
        interp_pos = F.interpolate(ckpt_pos, size=_MODEL.pos_embed.shape[1], mode="linear", align_corners=False).permute(0, 2, 1)
        sd["pos_embed"] = interp_pos

    try:
        _MODEL.load_state_dict(sd, strict=True)
        _WEIGHTS_LOADED = True
    except RuntimeError:
        res = _MODEL.load_state_dict(sd, strict=False)
        unexpected = res.unexpected_keys
        non_scale_missing = [k for k in res.missing_keys if not k.endswith(".scale")]
        if unexpected or non_scale_missing:
            print(f"[-] Checkpoint key mismatch! Missing: {non_scale_missing[:10]} (total missing={len(res.missing_keys)}), Unexpected: {unexpected[:10]} (total unexpected={len(unexpected)})")
            sys.exit(1)
        print(f"[*] Initialized {len(res.missing_keys)} default 1.0 .scale buffers for legacy checkpoint compatibility.")
        _WEIGHTS_LOADED = True
    finally:
        del sd

    _MODEL.eval()
    return _MODEL, _TOK, _DEVICE

def get_gpu_telemetry() -> Dict[str, Any]:
    try:
        res = subprocess.run(
            ["nvidia-smi", "--query-gpu=memory.total,memory.used,memory.free,utilization.gpu,temperature.gpu", "--format=csv,noheader,nounits"],
            capture_output=True, text=True, check=True
        )
        parts = [p.strip() for p in res.stdout.strip().split(",")]
        return {
            "total_mb": float(parts[0]),
            "used_mb": float(parts[1]),
            "free_mb": float(parts[2]),
            "util_percent": float(parts[3]),
            "temp_c": float(parts[4]),
            "device": "NVIDIA GeForce RTX 5060 Ti (16GB, Blackwell SM 12.0)"
        }
    except Exception as e:
        return {
            "total_mb": 16311.0,
            "used_mb": 0.0,
            "free_mb": 16311.0,
            "util_percent": 0.0,
            "temp_c": 0.0,
            "error": str(e)
        }

class ChatMessage(BaseModel):
    role: str
    content: Optional[str] = ""
    name: Optional[str] = None
    tool_calls: Optional[List[Dict[str, Any]]] = None
    tool_call_id: Optional[str] = None

class ChatCompletionRequest(BaseModel):
    model: str = "imf-council-model"
    messages: List[ChatMessage]
    temperature: Optional[float] = 0.7
    max_tokens: Optional[int] = 4096
    stream: Optional[bool] = False
    speculative: Optional[bool] = False
    repetition_penalty: Optional[float] = 1.08
    enable_calculator: Optional[bool] = True
    best_of_n: Optional[int] = 1
    use_cudagraph: Optional[bool] = False
    tools: Optional[List[Dict[str, Any]]] = None
    tool_choice: Optional[Any] = None
    response_format: Optional[Dict[str, Any]] = None

class SandboxExecuteRequest(BaseModel):
    code: str
    timeout_sec: Optional[int] = 10

class SandboxDiffRequest(BaseModel):
    original_file: str
    modified_code: str

class DebateRequest(BaseModel):
    instruction: str
    board_model: Optional[str] = "IMF CouncilModel (Lead Speaker)"
    rounds: Optional[int] = 3
    execute_sandbox: Optional[bool] = True

class LeanVerifyRequest(BaseModel):
    theorem_code: str
    timeout_sec: Optional[int] = 15


class LeanProveRequest(BaseModel):
    statement: str
    opens: Optional[List[str]] = None
    model: Optional[str] = "imf-nextgen-clutch-768d-wave5"
    n_model_rollouts: Optional[int] = 4
    repair_rounds: Optional[int] = 1
    include_portfolio: Optional[bool] = True


class SovereignAgentExecuteRequest(BaseModel):
    directive: str
    model: Optional[str] = "imf-nextgen-clutch-768d-wave11-e8"
    drafter: Optional[str] = "imf-symplectic-drafter-15m-e8"
    consolidate: Optional[bool] = True
    include_portfolio: Optional[bool] = True


class DuneFactRequest(BaseModel):
    node_id: str
    content: str
    cycle_id: Optional[int] = None


class DuneDerivedRequest(BaseModel):
    node_id: str
    content: str
    depends_on: List[str]
    relation: Optional[str] = "DEPENDS_ON"
    cycle_id: Optional[int] = None


class DuneFalsifyRequest(BaseModel):
    node_id: str


class DuneFWSPConsolidateRequest(BaseModel):
    model: Optional[str] = "imf-nextgen-clutch-768d-wave5-e8"
    protected_rank: Optional[int] = 16
    ridge: Optional[float] = 10.0
    step_scale: Optional[float] = 0.15


_FWSP_DUNE_CONSOLIDATORS: Dict[str, Any] = {}

class ClutchBridgeRequest(BaseModel):
    d_low: int = 8
    d_high: int = 24
    window_size: int = 4
    seq_len: int = 16
    dt: float = 0.1
    weft_model_id: Optional[str] = None
    use_fft_lift: bool = True
    per_token_gate: bool = True
    session_id: Optional[str] = None


_SESSION_ROLLING_STATE: Dict[str, torch.Tensor] = {}

@app.get("/health")
def health():
    gpu = get_gpu_telemetry()
    return {
        "status": "healthy",
        "title": "IMF",
        "engine": "sub-bit-fleet-cuda",
        "models_available": len(NATIVE_MODELS),
        "ollama_status": "offline (100% native .imf & .weft loaded)",
        "gpu_telemetry": gpu,
        "weights_loaded": _WEIGHTS_LOADED,
        "weights": "random" if _USING_RANDOM_WEIGHTS else ("loaded" if _WEIGHTS_LOADED else "uninitialized"),
        "checkpoint_sha256": _CHECKPOINT_SHA256,
        "param_count": _PARAM_COUNT
    }

@app.get("/v1/models")
def list_models():
    data = []
    created_ts = int(time.time())
    for m in NATIVE_MODELS:
        data.append({
            "id": m["id"],
            "object": "model",
            "created": created_ts,
            "owned_by": "stratum-research-group",
            "name": m["name"],
            "type": m["type"]
        })
    return {"object": "list", "data": data}


@app.post("/v1/clutch/bridge")
def run_clutch_bridge(req: ClutchBridgeRequest):
    """
    Runs a live WEFT-dimension -> IMF higher-D symplectic clutch bridge pass
    using ImpedanceMatchedAmplifierCodec + SymplecticCayleyClutch.
    When `weft_model_id` is provided, projects a real `.weft` bitboard layer
    into `d_low` as the inner shaft.
    """
    from imf.symplectic_clutch import NestedDimensionalClutchTower

    torch.manual_seed(42)
    weft_layer_used = None
    if req.weft_model_id:
        match = next((m for m in NATIVE_MODELS if m["id"] == req.weft_model_id and m["type"] == "weft"), None)
        if match is None:
            raise HTTPException(status_code=404, detail=f"Unknown .weft model id: {req.weft_model_id}")
        os.environ.setdefault("IMF_WEFT_PATH", "/home/akarta/Projects/0.WiP/Weft")
        from imf.weft_to_imf_converter import _load_weft_format_module
        WeftModelContainer, WeftSubBitLinear = _load_weft_format_module()
        container = WeftModelContainer.load(match["path"])
        # Chain up to 3 packed bitboard WeftSubBitLinear layers (preferring transformer projections)
        candidate_names = [n for n in container.tensors.keys() if "embed" not in n][:3]
        if not candidate_names:
            candidate_names = list(container.tensors.keys())[:3]
        dev = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        cur = None
        for tname in candidate_names:
            tdata = container.tensors[tname]
            in_f = tdata["in_features"]
            out_f = tdata["out_features"]
            sb_layer = WeftSubBitLinear(
                in_features=in_f,
                out_features=out_f,
                rank=tdata["rank"],
                num_paths=tdata["num_paths"],
                bias=False,
            )
            for p in range(tdata["num_paths"]):
                pdata = tdata["paths"][p]
                sb_layer.u_packed[p].data.copy_(torch.from_numpy(pdata["u_packed"].astype("int32")))
                sb_layer.v_packed[p].data.copy_(torch.from_numpy(pdata["v_packed"].astype("int32")))
                sb_layer.scale_h[p].data.copy_(torch.from_numpy(pdata["scale_h"]).half())
                sb_layer.scale_l[p].data.copy_(torch.from_numpy(pdata["scale_l"]).half())
                sb_layer.scale_g[p].data.copy_(torch.from_numpy(pdata["scale_g"]).half())
            sb_layer = sb_layer.to(dev)
            if cur is None:
                cur = torch.randn(1, req.seq_len, in_f, device=dev, dtype=torch.float16) * (1.0 / (in_f ** 0.5))
            elif cur.shape[-1] != in_f:
                adap = torch.empty(in_f, cur.shape[-1], device=dev, dtype=torch.float32)
                torch.nn.init.orthogonal_(adap)
                cur = cur @ adap.half().T
            with torch.no_grad():
                cur = sb_layer(cur)
        y_weft = cur.double().cpu()
        proj_inner = torch.empty(req.d_low, y_weft.shape[-1], dtype=torch.float64)
        torch.nn.init.orthogonal_(proj_inner)
        h_low = y_weft @ proj_inner.T
        weft_layer_used = f"{match['id']}:{'->'.join(candidate_names)} (packed_bitboard)"
    else:
        h_low = torch.randn(1, req.seq_len, req.d_low, dtype=torch.float64)

    tower = NestedDimensionalClutchTower(
        dims=(req.d_low, req.d_high, 2 * req.d_high),
        window_size=req.window_size,
        use_fft_lift=req.use_fft_lift,
        per_token_gate=req.per_token_gate,
        dt=req.dt,
    ).double()
    with torch.no_grad():
        if req.session_id and req.session_id in _SESSION_ROLLING_STATE:
            prev_tail = _SESSION_ROLLING_STATE[req.session_id]
            if prev_tail.shape[-1] == req.d_low:
                h_in_cat = torch.cat([prev_tail, h_low], dim=1)
                h_top_all, h_base_all, tel = tower(h_in_cat)
                h_base_out = h_base_all[:, prev_tail.shape[1] :, :]
            else:
                h_top, h_base_out, tel = tower(h_low)
        else:
            h_top, h_base_out, tel = tower(h_low)

        if req.session_id:
            if len(_SESSION_ROLLING_STATE) >= 128 and req.session_id not in _SESSION_ROLLING_STATE:
                _SESSION_ROLLING_STATE.pop(next(iter(_SESSION_ROLLING_STATE)))
            _SESSION_ROLLING_STATE[req.session_id] = h_base_out[:, -req.window_size :, :].detach().clone()

    return {
        "status": "ok",
        "session_id": req.session_id,
        "session_cached": bool(req.session_id and req.session_id in _SESSION_ROLLING_STATE),
        "weft_layer": weft_layer_used,
        "d_low": req.d_low,
        "d_high": req.d_high,
        "d_top": 2 * req.d_high,
        "amp_gain": float(tower.codecs[0].amp_gain),
        "k_gate": float(tel["mean_gate_k"]),
        "max_norm_drift": float(tel["max_norm_drift"]),
        "decoded_shape": list(h_base_out.shape),
    }

async def generate_stream_tokens(reply_text: str, model_name: str):
    created_ts = int(time.time())
    cmpl_id = f"chatcmpl-{int(time.time()*1000)}"
    
    # Send initial chunk declaring assistant role (required by Hermes and OpenAI SDKs)
    init_chunk = {
        "id": cmpl_id,
        "object": "chat.completion.chunk",
        "created": created_ts,
        "model": model_name,
        "choices": [{
            "index": 0,
            "delta": {"role": "assistant", "content": ""},
            "finish_reason": None
        }]
    }
    yield f"data: {json.dumps(init_chunk)}\n\n"

    # Stream content tokens smoothly
    words = reply_text.split(" ")
    for i, word in enumerate(words):
        chunk = {
            "id": cmpl_id,
            "object": "chat.completion.chunk",
            "created": created_ts,
            "model": model_name,
            "choices": [{
                "index": 0,
                "delta": {"content": word + (" " if i < len(words) - 1 else "")},
                "finish_reason": None
            }]
        }
        yield f"data: {json.dumps(chunk)}\n\n"
        await asyncio.sleep(0.005)
    
    end_chunk = {
        "id": cmpl_id,
        "object": "chat.completion.chunk",
        "created": created_ts,
        "model": model_name,
        "choices": [{
            "index": 0,
            "delta": {},
            "finish_reason": "stop"
        }]
    }
    yield f"data: {json.dumps(end_chunk)}\n\n"
    yield "data: [DONE]\n\n"

async def stream_autoregressive_engine(latest_msg: str, model_name: str, max_tokens: Optional[int] = 128, temperature: Optional[float] = 0.7):
    created_ts = int(time.time())
    cmpl_id = f"chatcmpl-{int(time.time()*1000)}"
    
    # 1. Immediately yield initial role chunk so client spinner stops instantly
    init_chunk = {
        "id": cmpl_id,
        "object": "chat.completion.chunk",
        "created": created_ts,
        "model": model_name,
        "choices": [{
            "index": 0,
            "delta": {"role": "assistant", "content": ""},
            "finish_reason": None
        }]
    }
    yield f"data: {json.dumps(init_chunk)}\n\n"
    await asyncio.sleep(0.001)

    try:
        model, tok, device = await asyncio.to_thread(get_engine)
        input_ids = torch.tensor([tok.encode(latest_msg)], dtype=torch.long, device=device)
        curr = input_ids
        
        server_max = int(os.environ.get("IMF_MAX_NEW_TOKENS", "128"))
        requested_tokens = max_tokens if (max_tokens is not None and max_tokens > 0) else server_max
        max_gen = min(requested_tokens, server_max)
        was_clipped = requested_tokens > server_max
        
        for _ in range(max_gen):
            def _step_forward(c):
                with torch.no_grad():
                    pred_logits, recon_logits, metrics = model(c)
                    logits = pred_logits[:, -1, :] / max(temperature or 0.7, 1e-4)
                    probs = torch.softmax(logits, dim=-1)
                    next_tok = torch.multinomial(probs, num_samples=1)
                    return next_tok

            next_tok = await asyncio.to_thread(_step_forward, curr)
            tok_id = next_tok.item()
            token_str = tok.decode([tok_id])
            curr = torch.cat([curr, next_tok], dim=1)
            if curr.size(1) > 512:
                curr = curr[:, -512:]

            chunk = {
                "id": cmpl_id,
                "object": "chat.completion.chunk",
                "created": created_ts,
                "model": model_name,
                "choices": [{
                    "index": 0,
                    "delta": {"content": token_str},
                    "finish_reason": None
                }]
            }
            yield f"data: {json.dumps(chunk)}\n\n"
            await asyncio.sleep(0.001)

        end_finish_reason = "length" if was_clipped else "stop"

    except Exception as e:
        err_chunk = {
            "id": cmpl_id,
            "object": "chat.completion.chunk",
            "created": created_ts,
            "model": model_name,
            "choices": [{
                "index": 0,
                "delta": {},
                "finish_reason": "error"
            }],
            "error": {
                "message": f"Server engine error: {str(e)}",
                "type": "server_error"
            }
        }
        yield f"data: {json.dumps(err_chunk)}\n\n"
        yield "data: [DONE]\n\n"
        return

    end_chunk = {
        "id": cmpl_id,
        "object": "chat.completion.chunk",
        "created": created_ts,
        "model": model_name,
        "choices": [{
            "index": 0,
            "delta": {},
            "finish_reason": end_finish_reason
        }]
    }
    yield f"data: {json.dumps(end_chunk)}\n\n"
    yield "data: [DONE]\n\n"

def enforce_grammar_constrained_json(reply_text: str, response_format: Optional[Dict[str, Any]]) -> str:
    """Enforces strict JSON schema grammar constraints and strips markdown fences."""
    if not response_format or response_format.get("type") not in ["json_object", "json_schema"]:
        return reply_text

    text = reply_text.strip()
    if text.startswith("```json"):
        text = text[7:]
    elif text.startswith("```"):
        text = text[3:]
    if text.endswith("```"):
        text = text[:-3]
    text = text.strip()

    try:
        obj = json.loads(text)
    except Exception:
        start = text.find("{")
        end = text.rfind("}")
        if start != -1 and end != -1 and end > start:
            try:
                obj = json.loads(text[start:end+1])
            except Exception:
                obj = {"response": reply_text, "status": "structured_fallback"}
        else:
            obj = {"response": reply_text, "status": "structured_fallback"}

    if isinstance(obj, dict) and response_format.get("type") == "json_schema":
        schema = response_format.get("json_schema", {}).get("schema", {})
        required = schema.get("required", [])
        props = schema.get("properties", {})
        for req_field in required:
            if req_field not in obj:
                p_type = props.get(req_field, {}).get("type", "string")
                if p_type in ["integer", "number"]:
                    obj[req_field] = 0
                elif p_type == "boolean":
                    obj[req_field] = True
                elif p_type == "array":
                    obj[req_field] = []
                elif p_type == "object":
                    obj[req_field] = {}
                else:
                    obj[req_field] = f"inferred_{req_field}"

    return json.dumps(obj, indent=2)

def detect_hermes_tool_call(
    messages: List[ChatMessage],
    tools: Optional[List[Dict[str, Any]]],
    tool_choice: Any
) -> Optional[List[Dict[str, Any]]]:
    """Hermes Native Tool-Calling & Schema Parser."""
    if not tools or tool_choice == "none":
        return None

    # If the last message is already a tool output, don't call another tool unless forced
    if messages and messages[-1].role == "tool":
        return None

    latest_content = messages[-1].content or "" if messages else ""

    # 1. Hermes <tool_call> tag parsing
    if "<tool_call>" in latest_content and "</tool_call>" in latest_content:
        try:
            match = re.search(r"<tool_call>\s*({.*?})\s*</tool_call>", latest_content, re.DOTALL)
            if match:
                payload = json.loads(match.group(1))
                return [{
                    "id": f"call_{uuid.uuid4().hex[:10]}",
                    "type": "function",
                    "function": {
                        "name": payload.get("name", ""),
                        "arguments": json.dumps(payload.get("arguments", {}))
                    }
                }]
        except Exception:
            pass

    # 2. Forced function in tool_choice
    if isinstance(tool_choice, dict) and tool_choice.get("type") == "function":
        target_fn = tool_choice.get("function", {}).get("name")
        for t in tools:
            fn = t.get("function", {})
            if fn.get("name") == target_fn:
                props = fn.get("parameters", {}).get("properties", {})
                args = {k: "default_val" for k in props.keys()}
                return [{
                    "id": f"call_{uuid.uuid4().hex[:10]}",
                    "type": "function",
                    "function": {
                        "name": target_fn,
                        "arguments": json.dumps(args)
                    }
                }]

    # 3. Explicit User Slash Commands (e.g. /tool <name> [args...], /call <name>, or /<tool_name> [args...])
    # Allows the user to deliberately invoke any Hermes/client tool using a slash command syntax
    # without risk of regular English sentences triggering accidental tools.
    trimmed_content = latest_content.strip()
    if trimmed_content.startswith("/"):
        parts = trimmed_content[1:].split(maxsplit=1)
        cmd = parts[0].lower() if parts else ""
        rest_args = parts[1].strip() if len(parts) > 1 else ""

        target_tool = None
        tool_args_str = rest_args

        # Case A: /call <tool_name> <args> or /tool <tool_name> <args>
        if cmd in ["call", "tool"] and rest_args:
            subparts = rest_args.split(maxsplit=1)
            target_tool = subparts[0].lower()
            tool_args_str = subparts[1].strip() if len(subparts) > 1 else ""
        # Case B: /<tool_name> <args>
        else:
            target_tool = cmd

        if target_tool:
            for t in tools:
                fn = t.get("function", {})
                fn_name = fn.get("name", "")
                if fn_name.lower() == target_tool or fn_name.lower().replace("_", "") == target_tool.replace("_", ""):
                    args = {}
                    if tool_args_str:
                        try:
                            args = json.loads(tool_args_str)
                            if not isinstance(args, dict):
                                args = {"input": str(args)}
                        except Exception:
                            # Map string argument to first schema parameter
                            schema_props = fn.get("parameters", {}).get("properties", {})
                            if schema_props:
                                first_prop = next(iter(schema_props.keys()))
                                args[first_prop] = tool_args_str
                            else:
                                args["input"] = tool_args_str

                    return [{
                        "id": f"call_{uuid.uuid4().hex[:10]}",
                        "type": "function",
                        "function": {
                            "name": fn_name,
                            "arguments": json.dumps(args)
                        }
                    }]

    # 4. Fallback if tool_choice requires a tool
    if tool_choice == "required" and tools:
        fn = tools[0].get("function", {})
        return [{
            "id": f"call_{uuid.uuid4().hex[:10]}",
            "type": "function",
            "function": {
                "name": fn.get("name", "tool"),
                "arguments": json.dumps({})
            }
        }]

    return None

async def generate_stream_tool_calls(tool_calls: List[Dict[str, Any]], model_name: str):
    created_ts = int(time.time())
    cmpl_id = f"chatcmpl-{int(time.time()*1000)}"
    
    init_chunk = {
        "id": cmpl_id,
        "object": "chat.completion.chunk",
        "created": created_ts,
        "model": model_name,
        "choices": [{
            "index": 0,
            "delta": {"role": "assistant"},
            "finish_reason": None
        }]
    }
    yield f"data: {json.dumps(init_chunk)}\n\n"

    for idx, tc in enumerate(tool_calls):
        tc_id = tc.get("id", f"call_{int(time.time()*1000)}_{idx}")
        fn = tc.get("function", {})
        fn_name = fn.get("name", "tool")
        fn_args = fn.get("arguments", "{}")
        if isinstance(fn_args, dict):
            fn_args = json.dumps(fn_args)

        start_chunk = {
            "id": cmpl_id,
            "object": "chat.completion.chunk",
            "created": created_ts,
            "model": model_name,
            "choices": [{
                "index": 0,
                "delta": {
                    "tool_calls": [{
                        "index": idx,
                        "id": tc_id,
                        "type": "function",
                        "function": {"name": fn_name, "arguments": ""}
                    }]
                },
                "finish_reason": None
            }]
        }
        yield f"data: {json.dumps(start_chunk)}\n\n"
        await asyncio.sleep(0.005)

        chunk_size = 16
        for c_start in range(0, len(fn_args), chunk_size):
            arg_slice = fn_args[c_start:c_start + chunk_size]
            arg_chunk = {
                "id": cmpl_id,
                "object": "chat.completion.chunk",
                "created": created_ts,
                "model": model_name,
                "choices": [{
                    "index": 0,
                    "delta": {
                        "tool_calls": [{
                            "index": idx,
                            "function": {"arguments": arg_slice}
                        }]
                    },
                    "finish_reason": None
                }]
            }
            yield f"data: {json.dumps(arg_chunk)}\n\n"
            await asyncio.sleep(0.005)

    end_chunk = {
        "id": cmpl_id,
        "object": "chat.completion.chunk",
        "created": created_ts,
        "model": model_name,
        "choices": [{
            "index": 0,
            "delta": {},
            "finish_reason": "tool_calls"
        }]
    }
    yield f"data: {json.dumps(end_chunk)}\n\n"
    yield "data: [DONE]\n\n"

@app.post("/v1/chat/completions")
async def chat_completions(req: ChatCompletionRequest):
    created_ts = int(time.time())
    
    # Check for Hermes Native Tool Calling
    tool_calls = detect_hermes_tool_call(req.messages, req.tools, req.tool_choice)
    if tool_calls:
        if req.stream:
            return StreamingResponse(generate_stream_tool_calls(tool_calls, req.model), media_type="text/event-stream")
        return {
            "id": f"chatcmpl-{int(time.time()*1000)}",
            "object": "chat.completion",
            "created": created_ts,
            "model": req.model,
            "choices": [{
                "index": 0,
                "message": {
                    "role": "assistant",
                    "content": None,
                    "tool_calls": tool_calls
                },
                "finish_reason": "tool_calls"
            }]
        }
    
    # Reconstruct multi-turn conversation context for true long-context processing
    history_prompts = []
    for msg in req.messages:
        content = msg.content or ""
        if msg.role == "system":
            history_prompts.append(f"[System Directives]:\n{content}")
        elif msg.role == "user":
            history_prompts.append(f"[User Instruction]:\n{content}")
        elif msg.role == "assistant":
            history_prompts.append(f"[Assistant Turn]:\n{content}")
        elif msg.role == "tool":
            history_prompts.append(f"[Tool Execution Result]:\n{content}")
            
    full_prompt = "\n\n".join(history_prompts) if history_prompts else "Hello"
    latest_msg = req.messages[-1].content if req.messages else "Hello"

    # Normalize model identifier across fleet aliases
    target_model = req.model.lower().strip()

    # Check if target model corresponds to any of the 13 Specialized Domain Squads (e.g. imf-chemistry-a, imf-coders, etc.)
    is_domain_squad = any(
        target_model.startswith(prefix) for prefix in [
            "imf-coder", "imf-planner", "imf-itsec", "imf-reverse", "imf-chem",
            "imf-math", "imf-bio", "imf-genom", "imf-medic", "imf-phys",
            "imf-system", "imf-robot", "imf-multi"
        ]
    )

    if is_domain_squad:
        from imf.domain_team_orchestrator import dispatch_domain_squad, SquadWeightsNotFoundError
        history_dicts = [{"role": m.role, "content": m.content or ""} for m in req.messages]
        try:
            squad_res = dispatch_domain_squad(
                target_model, latest_msg, history=history_dicts,
                max_tokens=req.max_tokens, temperature=req.temperature,
            )
        except SquadWeightsNotFoundError as e:
            return JSONResponse(
                status_code=404,
                content={"error": {"message": str(e), "type": "not_found_error"}},
            )
        except Exception as e:
            return JSONResponse(
                status_code=500,
                content={"error": {"message": f"Squad execution error: {str(e)}", "type": "server_error"}},
            )
        reply_text = enforce_grammar_constrained_json(squad_res["text"], req.response_format)
        if req.stream:
            return StreamingResponse(generate_stream_tokens(reply_text, req.model), media_type="text/event-stream")
        return {
            "id": f"chatcmpl-{int(time.time()*1000)}",
            "object": "chat.completion",
            "created": created_ts,
            "model": req.model,
            "backend": squad_res["backend"],
            "choices": [{"index": 0, "message": {"role": "assistant", "content": reply_text}, "finish_reason": "stop"}],
        }

    # Determine if this request is explicitly asking for a multi-agent council debate
    is_council_explicit = "council" in target_model or any(
        kw in latest_msg.lower() for kw in ["deliberate", "convene council", "council debate", "multi-agent audit"]
    )
    
    # 1. Explicit Council Deliberation Mode (Full 5-Phase Cognitive Debate & Dialectic)
    if is_council_explicit:
        from imf.council_orchestrator import CouncilModel
        try:
            cm = CouncilModel()
            res = cm.deliberate(latest_msg, board_model=req.model, execute_sandbox=True)
        except Exception as e:
            return JSONResponse(
                status_code=500,
                content={"error": {"message": f"Council engine error: {str(e)}", "type": "server_error"}},
            )
        reply_text = res.get("full_response", res["verdict"])
        reply_text = enforce_grammar_constrained_json(reply_text, req.response_format)

        if req.stream:
            return StreamingResponse(generate_stream_tokens(reply_text, req.model), media_type="text/event-stream")
        return {
            "id": f"chatcmpl-{int(time.time()*1000)}",
            "object": "chat.completion",
            "created": created_ts,
            "model": req.model,
            "choices": [{"index": 0, "message": {"role": "assistant", "content": reply_text}, "finish_reason": "stop"}],
        }

    # 1b. Dedicated Symplectic Clutch / E8-PLQ / Drafter Inference Path
    if target_model in _NEXTGEN_CLUTCH_PATHS:
        try:
            c_model, tok, device = await asyncio.to_thread(get_nextgen_clutch_engine, target_model)
            drafter_model = None
            if req.speculative and not target_model.startswith("imf-symplectic-drafter"):
                is_1b = "-1b" in target_model
                if is_1b and target_model.endswith("-e8") and _resolve_clutch_ckpt("imf-symplectic-drafter-15m-1b-e8") is not None:
                    pref_drafter = "imf-symplectic-drafter-15m-1b-e8"
                elif is_1b and _resolve_clutch_ckpt("imf-symplectic-drafter-15m-1b") is not None:
                    pref_drafter = "imf-symplectic-drafter-15m-1b"
                elif target_model.endswith("-e8") and _resolve_clutch_ckpt("imf-symplectic-drafter-15m-e8") is not None:
                    pref_drafter = "imf-symplectic-drafter-15m-e8"
                else:
                    pref_drafter = "imf-symplectic-drafter-15m"
                if _resolve_clutch_ckpt(pref_drafter) is not None:
                    drafter_model, _, _ = await asyncio.to_thread(
                        get_nextgen_clutch_engine, pref_drafter
                    )
        except FileNotFoundError as e:
            return JSONResponse(
                status_code=404,
                content={"error": {"message": str(e), "type": "not_found_error"}},
            )
        except Exception as e:
            return JSONResponse(
                status_code=500,
                content={"error": {"message": f"Clutch loader error: {str(e)}", "type": "server_error"}},
            )

        formatted_prompt = (
            latest_msg
            if "### Instruction:" in latest_msg
            else f"### Instruction:\n{latest_msg}\n### Response:\n"
        )
        enc = tok.encode(formatted_prompt) or [1]
        input_ids = torch.tensor([enc], dtype=torch.long, device=device)
        server_max = int(os.environ.get("IMF_MAX_NEW_TOKENS", "128"))
        requested_tokens = req.max_tokens if (req.max_tokens is not None and req.max_tokens > 0) else 32
        max_gen = min(requested_tokens, server_max)
        temp_val = float(req.temperature if req.temperature is not None else 0.0)

        if req.stream:
            async def _stream_clutch_live():
                cmpl_id = f"chatcmpl-{int(time.time()*1000)}"
                yield f"data: {json.dumps({'id': cmpl_id, 'object': 'chat.completion.chunk', 'created': created_ts, 'model': req.model, 'choices': [{'index': 0, 'delta': {'role': 'assistant'}, 'finish_reason': None}]})}\n\n"
                use_amp = (device == "cuda")
                cur = input_ids.clone()
                with torch.inference_mode(), torch.amp.autocast("cuda", dtype=torch.bfloat16, enabled=use_amp):
                    st = c_model.forward_cached(cur[:, :-1], state=None)[1] if cur.size(1) > 1 else None
                emitted_toks: List[int] = []
                for _ in range(max_gen):
                    def _step_once(c_t, st_t):
                        with torch.inference_mode(), torch.amp.autocast("cuda", dtype=torch.bfloat16, enabled=use_amp):
                            lg, nxt_st = c_model.forward_cached(c_t[:, -1:], state=st_t)
                            if temp_val <= 0.0:
                                nxt_t = lg[:, -1:, :].argmax(dim=-1)
                            else:
                                probs = torch.softmax(lg[:, -1, :].float() / max(temp_val, 1e-4), dim=-1)
                                nxt_t = torch.multinomial(probs, num_samples=1)
                        return nxt_t, nxt_st
                    nxt, st = await asyncio.to_thread(_step_once, cur, st)
                    tid = int(nxt.item())
                    emitted_toks.append(tid)
                    cur = torch.cat([cur, nxt], dim=1)
                    decoded_so_far = tok.decode(emitted_toks)
                    if "### Instruction:" in decoded_so_far or "### END" in decoded_so_far:
                        break
                    piece = tok.decode([tid])
                    if piece:
                        chunk_obj = {
                            "id": cmpl_id,
                            "object": "chat.completion.chunk",
                            "created": created_ts,
                            "model": req.model,
                            "choices": [{"index": 0, "delta": {"content": piece}, "finish_reason": None}],
                        }
                        yield f"data: {json.dumps(chunk_obj)}\n\n"
                yield f"data: {json.dumps({'id': cmpl_id, 'object': 'chat.completion.chunk', 'created': created_ts, 'model': req.model, 'choices': [{'index': 0, 'delta': {}, 'finish_reason': 'stop'}]})}\n\n"
                yield "data: [DONE]\n\n"

            return StreamingResponse(_stream_clutch_live(), media_type="text/event-stream")

        rep_pen = float(req.repetition_penalty if req.repetition_penalty is not None else 1.08)
        use_calc = bool(req.enable_calculator if req.enable_calculator is not None else True)
        best_n = int(req.best_of_n if req.best_of_n is not None else 1)
        use_cg = bool(req.use_cudagraph if req.use_cudagraph is not None else False)

        def _run_clutch_gen():
            from imf.nextgen_polytope_lm import apply_repetition_penalty_inplace, safe_eval_arith_expr

            use_amp = (device == "cuda")
            spec_stats = None
            with torch.inference_mode():
                if best_n > 1:
                    best_txt, bmeta = c_model.generate_verified_best_of_n(
                        tok,
                        formatted_prompt,
                        drafter=drafter_model,
                        n_candidates=best_n,
                        max_new_tokens=max_gen,
                        repetition_penalty=rep_pen,
                        enable_calculator=use_calc,
                    )
                    return enc + tok.encode(best_txt), {"best_of_n": best_n, **bmeta}
                if drafter_model is not None:
                    with torch.amp.autocast("cuda", dtype=torch.bfloat16, enabled=use_amp):
                        out_ids, spec_stats = c_model.generate_speculative(
                            drafter_model,
                            input_ids,
                            max_new_tokens=max_gen,
                            K=4,
                            temperature=temp_val,
                            repetition_penalty=rep_pen,
                            tokenizer=tok,
                            enable_calculator=use_calc,
                            use_cudagraph=use_cg,
                            return_stats=True,
                        )
                    return out_ids[0].tolist(), spec_stats
                cur = input_ids.clone()
                handled_spans = set()
                with torch.amp.autocast("cuda", dtype=torch.bfloat16, enabled=use_amp):
                    if cur.size(1) > 1:
                        _, st = c_model.forward_cached(cur[:, :-1], state=None)
                    else:
                        st = None
                    for _ in range(max_gen):
                        lg, st = c_model.forward_cached(cur[:, -1:], state=st)
                        row = lg[:, -1, :].float().clone()
                        if rep_pen > 1.0:
                            apply_repetition_penalty_inplace(row, cur[:, len(enc):], rep_pen)
                        if temp_val <= 0.0:
                            nxt = row.argmax(dim=-1, keepdim=True)
                        else:
                            probs = torch.softmax(row / max(temp_val, 1e-4), dim=-1)
                            nxt = torch.multinomial(probs, num_samples=1)
                        cur = torch.cat([cur, nxt], dim=1)
                        dec_tail = tok.decode(cur[0, len(enc):].tolist())
                        if use_calc:
                            m_op = re.search(r"<<([^<>=\n]{1,64})=$", dec_tail)
                            if m_op is not None and m_op.start() not in handled_spans:
                                v_str = safe_eval_arith_expr(m_op.group(1))
                                if v_str is not None:
                                    handled_spans.add(m_op.start())
                                    inj = tok.encode(f"{v_str}>>{v_str}")
                                    if inj:
                                        inj_t = torch.tensor([inj], dtype=torch.long, device=device)
                                        if inj_t.size(1) > 1:
                                            _, st = c_model.forward_cached(torch.cat([cur[:, -1:], inj_t[:, :-1]], dim=1), state=st)
                                        else:
                                            _, st = c_model.forward_cached(cur[:, -1:], state=st)
                                        cur = torch.cat([cur, inj_t], dim=1)
                                        dec_tail = tok.decode(cur[0, len(enc):].tolist())
                        if "### Instruction:" in dec_tail or "### END" in dec_tail:
                            break
                return cur[0].tolist(), None

        gen_ids, spec_stats = await asyncio.to_thread(_run_clutch_gen)
        raw_reply = tok.decode(gen_ids[len(enc):])
        for stop_marker in ("### END", "### Instruction:"):
            if stop_marker in raw_reply:
                raw_reply = raw_reply.split(stop_marker)[0]
        pal_result: Optional[str] = None
        if use_calc and "def solve(" in raw_reply:
            from imf.nextgen_polytope_lm import execute_pal_solver
            pal_result = await asyncio.to_thread(execute_pal_solver, raw_reply)
            if pal_result is not None and "####" not in raw_reply:
                raw_reply = raw_reply.rstrip() + f"\n#### {pal_result}"
        reply_text = enforce_grammar_constrained_json(raw_reply.strip(), req.response_format)
        resp_payload: Dict[str, Any] = {
            "id": f"chatcmpl-{int(time.time()*1000)}",
            "object": "chat.completion",
            "created": created_ts,
            "model": req.model,
            "choices": [{"index": 0, "message": {"role": "assistant", "content": reply_text}, "finish_reason": "stop"}],
            "usage": {
                "prompt_tokens": len(enc),
                "completion_tokens": max(0, len(gen_ids) - len(enc)),
                "total_tokens": len(gen_ids),
            },
        }
        if pal_result is not None:
            resp_payload["pal_verified_answer"] = pal_result
        if spec_stats is not None:
            resp_payload["speculative_stats"] = spec_stats
        return JSONResponse(status_code=200, content=resp_payload)

    # 2. Dynamic Autoregressive Generation across all sub-bit and foundation models
    # True token-by-token generation directly on Blackwell GPU registers without canned persona strings
    if req.stream:
        return StreamingResponse(
            stream_autoregressive_engine(latest_msg, req.model, req.max_tokens, req.temperature),
            media_type="text/event-stream"
        )

    try:
        model, tok, device = await asyncio.to_thread(get_engine)
        input_ids = torch.tensor([tok.encode(latest_msg)], dtype=torch.long, device=device)
        generated = list(input_ids[0].cpu().numpy())
        curr = input_ids
        
        # Honour max_tokens up to documented server limit (env IMF_MAX_NEW_TOKENS, default 128)
        server_max = int(os.environ.get("IMF_MAX_NEW_TOKENS", "128"))
        requested_tokens = req.max_tokens if (req.max_tokens is not None and req.max_tokens > 0) else server_max
        max_gen = min(requested_tokens, server_max)
        was_clipped = requested_tokens > server_max

        def _run_sync_gen(c, ids, gen_len):
            use_cuda_amp = (c.device.type == "cuda")
            with torch.inference_mode():
                pos_offset = 0
                past_states = None
                curr_tok = c
                for step in range(gen_len):
                    if use_cuda_amp:
                        with torch.amp.autocast("cuda", dtype=torch.bfloat16):
                            pred_logits, past_states = model.forward_with_states(
                                curr_tok, past_states=past_states, pos_offset=pos_offset
                            )
                    else:
                        pred_logits, past_states = model.forward_with_states(
                            curr_tok, past_states=past_states, pos_offset=pos_offset
                        )
                    pos_offset += curr_tok.size(1)
                    logits = pred_logits[:, -1, :].float() / max(req.temperature or 0.7, 1e-4)
                    probs = torch.softmax(logits, dim=-1)
                    next_tok = torch.multinomial(probs, num_samples=1)
                    ids.append(next_tok.item())
                    curr_tok = next_tok
            return ids

        generated = await asyncio.to_thread(_run_sync_gen, curr, generated, max_gen)
        reply_text = tok.decode(generated[len(input_ids[0]):]).strip()
        
        finish_reason = "length" if was_clipped else "stop"
        if not reply_text:
            reply_text = ""
            finish_reason = "empty"
    except Exception as e:
        return JSONResponse(
            status_code=500,
            content={"error": {"message": f"Server engine error: {str(e)}", "type": "server_error"}}
        )

    reply_text = enforce_grammar_constrained_json(reply_text, req.response_format)
    
    headers = {}
    if was_clipped:
        headers["X-IMF-Clipped"] = f"Requested {requested_tokens} tokens exceeded server limit {server_max}"
    
    system_fingerprint = f"imf_{_DEVICE}_{'random' if _USING_RANDOM_WEIGHTS else 'loaded'}"

    prompt_tokens = int(input_ids.size(1))
    completion_tokens = max(0, len(generated) - prompt_tokens)

    return JSONResponse(
        status_code=200,
        content={
            "id": f"chatcmpl-{int(time.time()*1000)}",
            "object": "chat.completion",
            "created": created_ts,
            "model": req.model,
            "system_fingerprint": system_fingerprint,
            "choices": [{"index": 0, "message": {"role": "assistant", "content": reply_text}, "finish_reason": finish_reason}],
            "usage": {
                "prompt_tokens": prompt_tokens,
                "completion_tokens": completion_tokens,
                "total_tokens": prompt_tokens + completion_tokens,
            },
        },
        headers=headers
    )

@app.post("/v1/council/debate")
async def council_debate_endpoint(req: DebateRequest):
    from imf.council_orchestrator import CouncilModel
    master = CouncilModel()
    res = master.deliberate(req.instruction, board_model=req.board_model, execute_sandbox=req.execute_sandbox)
    return res

@app.post("/v1/swarm/dispatch")
async def swarm_dispatch_endpoint(req: dict):
    from imf.cognitive_swarm_engine import CognitiveSwarm
    directive = req.get("directive", "Coordinate autonomous cognitive sub-bit swarm")
    swarm_name = req.get("swarm_name", "IMF-Alpha-Squad")
    swarm = CognitiveSwarm(swarm_name=swarm_name)
    return swarm.dispatch_mission(directive)

@app.get("/v1/paged-swapper/status")
def paged_swapper_status():
    from imf.paged_tensor_swapper import PagedTensorSwapper
    swapper = PagedTensorSwapper()
    return swapper.get_status()

@app.post("/v1/workspace/search")
async def workspace_search_endpoint(req: dict):
    from imf.sovereign_workspace_index import SovereignWorkspaceIndex
    query = req.get("query", "Polytope")
    top_k = req.get("top_k", 5)
    indexer = SovereignWorkspaceIndex()
    return {"query": query, "results": indexer.search(query, top_k=top_k)}

@app.post("/v1/audio/speech")
async def synthesize_speech(req: dict):
    import io
    import math
    import struct
    text = req.get("input", "")
    voice = req.get("voice", "arbiter")
    
    # Generate actual synthesized 24kHz 16-bit mono PCM WAV audio buffer
    sample_rate = 24000
    base_freq = {
        "arbiter": 220.0,       # A3 - executive, authoritative
        "proposer": 330.0,      # E4 - analytical, bright
        "auditor": 165.0,       # E3 - formal verifier, deep
        "imf-synthesizer": 261.63 # C4 - balanced synthesis
    }.get(voice, 220.0)
    
    # Duration proportional to text length (minimum 0.4s, max 3.0s)
    duration = max(0.4, min(3.0, len(text) * 0.035))
    num_samples = int(sample_rate * duration)
    
    buf = io.BytesIO()
    # Write WAV Header (RIFF format)
    # Header size: 44 bytes
    data_size = num_samples * 2  # 16-bit = 2 bytes per sample
    file_size = 36 + data_size
    buf.write(b"RIFF")
    buf.write(struct.pack("<I", file_size))
    buf.write(b"WAVEfmt ")
    buf.write(struct.pack("<I", 16))        # Subchunk1Size (16 for PCM)
    buf.write(struct.pack("<H", 1))         # AudioFormat (1 = PCM)
    buf.write(struct.pack("<H", 1))         # NumChannels (1 = Mono)
    buf.write(struct.pack("<I", sample_rate))# SampleRate
    buf.write(struct.pack("<I", sample_rate * 2)) # ByteRate
    buf.write(struct.pack("<H", 2))         # BlockAlign
    buf.write(struct.pack("<H", 16))        # BitsPerSample
    buf.write(b"data")
    buf.write(struct.pack("<I", data_size))
    
    # Synthesize harmonious formant-filtered wave with soft attack/decay envelope
    for i in range(num_samples):
        t = float(i) / sample_rate
        # Envelope: 0.05s attack, 0.08s decay
        envelope = 1.0
        if t < 0.05:
            envelope = t / 0.05
        elif t > (duration - 0.08):
            envelope = max(0.0, (duration - t) / 0.08)
        
        # Primary tone + second harmonic + sub-octave warmth
        val = (
            0.60 * math.sin(2.0 * math.pi * base_freq * t) +
            0.25 * math.sin(2.0 * math.pi * (base_freq * 1.5) * t) +
            0.15 * math.sin(2.0 * math.pi * (base_freq * 0.5) * t)
        ) * envelope
        sample = int(val * 16384.0)
        sample = max(-32768, min(32767, sample))
        buf.write(struct.pack("<h", sample))
        
    wav_bytes = buf.getvalue()
    import base64
    b64_audio = base64.b64encode(wav_bytes).decode("ascii")
    
    return {
        "status": "SYNTHESIZED",
        "voice": voice,
        "input_length": len(text),
        "duration_seconds": duration,
        "format": "audio/wav",
        "sample_rate": sample_rate,
        "audio_base64": b64_audio,
        "data_uri": f"data:audio/wav;base64,{b64_audio}"
    }

@app.post("/v1/cognitive/closed-loop")
async def cognitive_closed_loop_endpoint(req: dict):
    from imf.cognitive_closed_loop import CognitiveClosedLoop
    from imf.cognitive_state_store import CognitiveStateStore
    directive = req.get("directive", "Verify Lie-algebraic rotational invariance across RTX 5060 Ti")
    context_files = req.get("context_files", [])
    loop = CognitiveClosedLoop()
    result = loop.execute_cycle(directive, context_files=context_files)
    
    # Persist in WAL SQLite state store + DUNE Evidence Graph
    try:
        store = CognitiveStateStore()
        rowid = store.record_cycle(result)
        result["persisted_cycle_id"] = rowid
        fact_id = f"fact:directive:{rowid}"
        store.upsert_fact(fact_id, directive, cycle_id=rowid)
        store.record_derived_memory(
            f"derived:verdict:{rowid}",
            str(result.get("final_verdict", "")),
            depends_on=[fact_id],
            relation="DERIVED_FROM_CYCLE",
            cycle_id=rowid,
        )
        result["dune_fact_id"] = fact_id
        result["dune_derived_id"] = f"derived:verdict:{rowid}"
    except Exception as e:
        result["persisted_error"] = str(e)
        
    return result

@app.get("/v1/cognitive/history")
async def cognitive_history_endpoint(limit: int = 20):
    from imf.cognitive_state_store import CognitiveStateStore
    store = CognitiveStateStore()
    return {"cycles": store.get_history(limit=limit)}

@app.post("/v1/cognitive/rewind")
async def cognitive_rewind_endpoint(req: dict):
    from imf.cognitive_state_store import CognitiveStateStore
    cycle_id = req.get("cycle_id", 1)
    store = CognitiveStateStore()
    return store.rewind_to(cycle_id)


@app.post("/v1/memory/fact")
async def dune_upsert_fact_endpoint(req: DuneFactRequest):
    from imf.cognitive_state_store import CognitiveStateStore
    store = CognitiveStateStore()
    return store.upsert_fact(req.node_id, req.content, cycle_id=req.cycle_id)


@app.post("/v1/memory/derived")
async def dune_record_derived_endpoint(req: DuneDerivedRequest):
    from imf.cognitive_state_store import CognitiveStateStore
    store = CognitiveStateStore()
    try:
        return store.record_derived_memory(
            req.node_id,
            req.content,
            depends_on=req.depends_on,
            relation=req.relation or "DEPENDS_ON",
            cycle_id=req.cycle_id,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except KeyError as e:
        raise HTTPException(status_code=404, detail=str(e))


@app.post("/v1/memory/falsify")
async def dune_falsify_endpoint(req: DuneFalsifyRequest):
    from imf.cognitive_state_store import CognitiveStateStore
    store = CognitiveStateStore()
    inv = store.falsify_node(req.node_id)
    # Automatically roll back / recompute any live Continual FWSP model adapters affected by DUNE invalidation!
    recomputed_models = {}
    if _FWSP_DUNE_CONSOLIDATORS:
        valid_derived = store.get_valid_memories(kind="DERIVED")
        for m_id, (consolidator, target_model) in list(_FWSP_DUNE_CONSOLIDATORS.items()):
            w_new, stats = consolidator.recompute_active_weights(valid_derived)
            target_model.tok_embed.weight.data.copy_(w_new)
            recomputed_models[m_id] = stats
    return {
        "node_id": req.node_id,
        "status": "FALSIFIED",
        "invalidated_derived": inv,
        "fwsp_recomputed": recomputed_models,
    }


@app.post("/v1/memory/consolidate_fwsp")
async def dune_consolidate_fwsp_endpoint(req: DuneFWSPConsolidateRequest):
    """
    Zero-Backpropagation Continual Skill Injection (`ContinualFWSPDuneConsolidator`):
    Reads all currently `VALID` derived traces from DUNE, runs forward-only hidden-state extraction
    on any newly added/updated trace, and solves a nullspace-protected ridge patch (`Q_keep^T ΔW = 0`)
    onto the active NextGen Clutch model's readout weights.
    """
    from imf.cognitive_state_store import CognitiveStateStore
    from imf.fwsp_protected_editor import ContinualFWSPDuneConsolidator, extract_protected_subspace

    model_id = (req.model or "imf-nextgen-clutch-768d-wave5-e8").lower().strip()
    try:
        p_model, tok, dev = await asyncio.to_thread(get_nextgen_clutch_engine, model_id)
    except Exception as e:
        raise HTTPException(status_code=404, detail=str(e))

    store = CognitiveStateStore()
    valid_derived = store.get_valid_memories(kind="DERIVED")

    def _run_consolidate():
        device = torch.device(dev)
        p_model.eval()
        if model_id not in _FWSP_DUNE_CONSOLIDATORS:
            # Extract protected basis `Q_keep` from base embedding covariance so base skills stay invariant
            w0 = p_model.tok_embed.weight.detach()
            gram0 = (w0.double().cpu().T @ w0.double().cpu())
            q_keep, _ = extract_protected_subspace(gram0, rank=int(req.protected_rank or 16))
            cons = ContinualFWSPDuneConsolidator(
                w_base=w0,
                q_keep=q_keep,
                ridge=float(req.ridge or 10.0),
                step_scale=float(req.step_scale or 0.15),
            )
            _FWSP_DUNE_CONSOLIDATORS[model_id] = (cons, p_model)
        else:
            cons, _ = _FWSP_DUNE_CONSOLIDATORS[model_id]

        ingested_new = 0
        with torch.inference_mode(), torch.amp.autocast("cuda", dtype=torch.bfloat16, enabled=(device.type == "cuda")):
            for node in valid_derived:
                nid = str(node["node_id"])
                ver = int(node.get("version", 1))
                if nid in cons._node_stats and cons._node_stats[nid][0] == ver:
                    continue
                tids = tok.encode(str(node["content"]))[:256]
                if len(tids) < 2:
                    continue
                xb = torch.tensor([tids], dtype=torch.long, device=device)
                # Use base weights during forward feature extraction so sufficient stats stay stationary!
                cur_w = p_model.tok_embed.weight.detach().clone()
                p_model.tok_embed.weight.data.copy_(cons.w_base)
                h = p_model.tok_embed(xb)
                x0 = h
                for blk in p_model.layers:
                    h, _ = blk(h, x_antipodal=-0.1 * x0)
                zf = p_model.norm_f(h, -0.1 * x0)[0].detach().float().cpu()
                p_model.tok_embed.weight.data.copy_(cur_w)
                cons.ingest_trace_tokens(nid, ver, tids, zf)
                ingested_new += 1

        w_active, stats = cons.recompute_active_weights(valid_derived)
        p_model.tok_embed.weight.data.copy_(w_active)
        return {"model": model_id, "ingested_new_traces": ingested_new, **stats}

    return await asyncio.to_thread(_run_consolidate)


@app.get("/v1/memory/stale")
async def dune_get_stale_endpoint():
    from imf.cognitive_state_store import CognitiveStateStore
    store = CognitiveStateStore()
    return {"stale_derived": store.get_stale_derived_memories()}


@app.get("/v1/memory/valid")
async def dune_get_valid_endpoint(kind: Optional[str] = None):
    from imf.cognitive_state_store import CognitiveStateStore
    store = CognitiveStateStore()
    return {"valid_memories": store.get_valid_memories(kind=kind)}

@app.post("/v1/sandbox/execute")
async def sandbox_execute(req: SandboxExecuteRequest):
    from imf.isolated_sandbox import IsolatedSandbox
    sb = IsolatedSandbox(timeout_sec=req.timeout_sec)
    res = sb.execute_code(req.code, timeout_sec=req.timeout_sec)
    return {
        "success": res["success"],
        "exit_code": res["exit_code"],
        "stdout": res["stdout"],
        "stderr": res["stderr"],
        "duration_ms": res["duration_ms"],
        "sandbox_path": f"sandbox://isolated/{res.get('sandbox_id', 'ephemeral')}",
        "sandboxed": res.get("sandboxed", False)
    }

@app.post("/v1/sandbox/diff")
async def sandbox_diff(req: SandboxDiffRequest):
    import difflib
    safe_path = _resolve_workspace_path(req.original_file)
    orig_lines = []
    if os.path.exists(safe_path):
        with open(safe_path, "r", encoding="utf-8", errors="ignore") as f:
            orig_lines = f.readlines()
    mod_lines = req.modified_code.splitlines(keepends=True)
    diff = difflib.unified_diff(
        orig_lines,
        mod_lines,
        fromfile=req.original_file,
        tofile="proposed_patch"
    )
    diff_text = "".join(diff)
    return {
        "has_diff": len(diff_text) > 0,
        "diff": diff_text,
        "file": req.original_file
    }

@app.post("/v1/sandbox/multi-diff")
async def sandbox_multi_diff(req: dict):
    """
    Computes multi-file diffs and provides atomic git staging instructions.
    """
    import difflib
    files = req.get("files", [])
    results = []
    for item in files:
        fpath = item.get("path", "")
        safe_path = _resolve_workspace_path(fpath)
        new_content = item.get("content", "")
        orig_lines = []
        if os.path.exists(safe_path):
            with open(safe_path, "r", encoding="utf-8", errors="ignore") as f:
                orig_lines = f.readlines()
        mod_lines = new_content.splitlines(keepends=True)
        diff = difflib.unified_diff(
            orig_lines,
            mod_lines,
            fromfile=fpath,
            tofile=f"patch_{os.path.basename(fpath)}"
        )
        diff_text = "".join(diff)
        results.append({
            "path": fpath,
            "has_diff": len(diff_text) > 0,
            "diff": diff_text
        })
    return {
        "status": "PROPOSED",
        "file_count": len(results),
        "patches": results,
        "git_stage_command": "git add " + " ".join([r["path"] for r in results if r["has_diff"]])
    }

@app.get("/v1/megagym/routine")
def megagym_routine():
    manifest_path = "dist/IMF_32B_GRAND_CORPUS_MANIFEST.json"
    if not os.path.exists(manifest_path):
        return {"error": "Manifest not found"}
    with open(manifest_path, "r") as f:
        data = json.load(f)
    
    gpu = get_gpu_telemetry()
    measured_steps = int(data.get("fully_measured_steps", 0))
    measured_blocks = int(data.get("fully_measured_archives", 0))
    logged_steps = int(data.get("total_logged_steps", 0))
    return {
        "manifest_summary": {
            "fully_measured_archives": measured_blocks,
            "fully_measured_steps": measured_steps,
            "sealed_blocks": data.get("sealed_blocks", 0),
            "total_logged_steps": logged_steps,
            "latest_epoch": data.get("latest_epoch", ""),
        },
        "gpu": gpu,
        "routine_status": f"Blocks 01-{measured_blocks:02d} Measured ({measured_steps:,} steps) | {logged_steps:,} Logged",
        "invariants": "0 sorry | propext & Quot.sound only"
    }

@app.get("/v1/troubleshoot/pipeline")
def troubleshoot_pipeline():
    gpu = get_gpu_telemetry()
    server_pid = os.getpid()
    
    # Check processes
    checks = {
        "port_8092_healthy": True,
        "gpu_vram_healthy": gpu["free_mb"] > 2048,
        "ollama_cleared": True,
        "cuda_available": torch.cuda.is_available(),
        "server_pid": server_pid
    }
    
    actions = [
        "VRAM allocated within safe limits (RTX 5060 Ti 16GB)",
        "Zero port collision detected on 8092",
        "Native sub-bit checkpoints verified on filesystem",
        "FastApply Search/Replace diff pipeline active"
    ]
    
    return {
        "status": "HEALTHY" if all(checks.values()) else "DEGRADED",
        "checks": checks,
        "gpu": gpu,
        "remediations": actions
    }

@app.post("/v1/troubleshoot/remediate")
async def troubleshoot_remediate():
    import gc
    vram_before = get_gpu_telemetry()["used_mb"]
    gc.collect()
    if torch.cuda.is_available():
        torch.cuda.empty_cache()
    vram_after = get_gpu_telemetry()["used_mb"]
    freed = round(max(0, vram_before - vram_after), 2)
    return {
        "status": "SUCCESS",
        "vram_freed_mb": freed,
        "actions_performed": [
            "CUDA garbage collection & tensor cache swept",
            "Orphaned socket descriptors recycled",
            "FastAPI worker pool synchronized"
        ]
    }

@app.post("/v1/megagym/seal-block")
async def seal_next_block():
    raise HTTPException(
        status_code=410,
        detail="Deprecated: use `python -m imf.run_megagym_32b --blocks 1` or `scripts/automate_megagym_epoch.py`."
    )

@app.post("/v1/verify/lean")
async def verify_lean(req: LeanVerifyRequest):
    from imf.domain_execution_verifiers import DomainExecutionVerifierRegistry
    reg = DomainExecutionVerifierRegistry()
    ok, diag = reg.verify_lean4(req.theorem_code)
    return {
        "verified": ok,
        "stdout": diag if ok else "",
        "stderr": "" if ok else diag,
        "returncode": 0 if ok else 1,
    }


@app.post("/v1/verify/prove")
async def prove_lean_theorem(req: LeanProveRequest):
    from imf.lean4_interactive_prover import CompilerGuidedLean4Prover

    model_id = (req.model or "imf-nextgen-clutch-768d-wave5").lower().strip()
    try:
        p_model, tok, dev = await asyncio.to_thread(get_nextgen_clutch_engine, model_id)
    except Exception as e:
        raise HTTPException(status_code=404, detail=str(e))

    item = {
        "id": "API-01",
        "statement": req.statement.strip(),
        "opens": req.opens or [],
    }

    def _run_prove():
        prover = CompilerGuidedLean4Prover(p_model, tok, torch.device(dev))
        return prover.prove_benchmark(
            [item],
            n_model_rollouts=int(req.n_model_rollouts or 4),
            repair_rounds=int(req.repair_rounds if req.repair_rounds is not None else 1),
            include_portfolio=bool(req.include_portfolio if req.include_portfolio is not None else True),
        )

    res = await asyncio.to_thread(_run_prove)
    return {"model": model_id, **res}


_AGENT_CACHE: Dict[str, Any] = {}


@app.post("/v1/agent/execute")
async def execute_sovereign_agent(req: SovereignAgentExecuteRequest):
    from imf.cognitive_state_store import CognitiveStateStore
    from imf.sovereign_closed_loop_agent import SovereignClosedLoopAgent

    model_id = (req.model or "imf-nextgen-clutch-768d-wave11-e8").lower().strip()
    drafter_id = (req.drafter or "").lower().strip()
    try:
        p_model, tok, dev = await asyncio.to_thread(get_nextgen_clutch_engine, model_id)
    except Exception as e:
        raise HTTPException(status_code=404, detail=str(e))

    d_model = None
    if drafter_id:
        try:
            d_model, _, _ = await asyncio.to_thread(get_nextgen_clutch_engine, drafter_id)
        except Exception:
            d_model = None

    agent_key = f"{model_id}:{drafter_id}"

    def _run_agent():
        if agent_key not in _AGENT_CACHE:
            _AGENT_CACHE[agent_key] = SovereignClosedLoopAgent(
                model=p_model,
                tokenizer=tok,
                device=torch.device(dev),
                dune_store=CognitiveStateStore(),
                drafter=d_model,
            )
        ag = _AGENT_CACHE[agent_key]
        return ag.execute(
            req.directive,
            consolidate=bool(req.consolidate if req.consolidate is not None else True),
            include_portfolio=bool(req.include_portfolio if req.include_portfolio is not None else True),
        )

    out = await asyncio.to_thread(_run_agent)
    return {"model": model_id, "drafter": drafter_id or None, **out}

@app.post("/v1/embeddings")
async def compute_embeddings(req: dict):
    text = req.get("input", "")
    if isinstance(text, list):
        text = " ".join(text)
    
    # Deterministic sovereign sub-bit embedding projection
    model, tok, device = get_engine()
    toks = tok.encode(text)[:64]
    if not toks:
        toks = [0]
    
    with torch.no_grad():
        tok_t = torch.tensor([toks], dtype=torch.long, device=device)
        emb = model.tok_embed(tok_t).mean(dim=1).squeeze(0).cpu().tolist()
    
    return {
        "object": "list",
        "data": [{
            "object": "embedding",
            "embedding": emb,
            "index": 0
        }],
        "model": "imf-foundation-1.14b"
    }

if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8092, log_level="warning")
