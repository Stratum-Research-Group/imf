# Native IMF Architectural Checkpoints Upgrade & Overhaul Specification
**System Document:** IMF-SPEC-ARCH-UPGRADE  
**Scope:** Complete Modernization of `./checkpoints/*.imf` Foundation Models  
**Execution Target:** Blackwell SM 12.0 Silicon & AVX-512 Host Microcode  
**Status:** Architecture Design, Target Topology & Invariant Manifest  

---

## 1. Executive Summary & Defect Diagnosis

An audit of the existing root `.imf` architectural checkpoints in `./checkpoints/` reveals that several foundational models:
1. **Rely on 2024 Legacy Layouts:** Models such as `imf_foundation_1b.imf` were initialized as pure Lean 4 proof-token generators rather than general-purpose conversational reasoning engines.
2. **Contain Sparse Allocations:** Large checkpoints like `imf_70b_plq_architecture.imf` and `llama_3.3_70b_reasoning_core_full.imf` were scaffolded with sparse zero-byte structures rather than densely packed LittleBit-2 factorized bitboards.
3. **Lack Dual-SVID Multi-Path Factorization:** While modern WEFT models (`GenerationBeta_WEFT7`) utilize dual-path rank-64 bitboards with tri-scale vectors ($h, l, g$), legacy `.imf` files only stored raw uncompressed weight layers or 1-bit sign matrices.

This document details the **architectural overhaul** to upgrade all native IMF architectural checkpoints into production-grade, densely packed, dual-path sub-bit reasoning models.

---

## 2. Target Checkpoint Architectures & Specifications

```
                     ┌────────────────────────────────────────────────────────┐
                     │          IMF FOUNDATION ARCHITECTURAL HIERARCHY        │
                     └───────────────────────────┬────────────────────────────┘
                                                 │
            ┌────────────────────────────────────┼────────────────────────────────────┐
            ▼                                    ▼                                    ▼
   ┌─────────────────┐                  ┌─────────────────┐                  ┌─────────────────┐
   │ IMF-1.14B-Nova  │                  │  IMF-7B-Gosset  │                  │   IMF-70B-PLQ   │
   │  Prover Core    │                  │  Lattice MoPE   │                  │  Reasoning SOTA │
   │ (1.58b DualBit) │                  │  (1.42b E8 VQ)  │                  │ (1.25b Leech24) │
   └─────────────────┘                  └─────────────────┘                  └─────────────────┘
```

### 2.1 IMF-Foundation-1.14B (Nova Prover Core)
- **Target File:** `checkpoints/imf_foundation_1b_v2.imf`
- **Base Topology:** 24 Layers, 2048 Hidden Dim, 16 Attention Heads, 4 KV Heads (GQA).
- **Sub-Bit Quantization:**
  - Attention projections: LittleBit-2 Dual-Path Rank-32 Bitboards ($1.58 \text{ bits/weight}$).
  - MLP projections: Gated SwiGLU with 4-bit radial Matryoshka energy scaling.
- **Hardware Mapping:**
  - AMD Zen 4/5: AVX-512 `VPOPCNTDQ` executes 512 parameters per cycle.
  - NVIDIA RTX 5060 Ti: Fits entirely in $380 \text{ MB}$ of VRAM; inference throughput $> 320 \text{ tokens/s}$.
- **Core Specialization:** Formal interactive theorem proving (Lean 4), formal syntax validation, and lemma factoring.

### 2.2 IMF-Foundation-7B-Gosset (Exceptional Geometry Core)
- **Target File:** `checkpoints/imf_foundation_7b_gosset_v2.imf`
- **Base Topology:** 32 Layers, 4096 Hidden Dim, 32 Attention Heads, 8 KV Heads (GQA), 128k Context Window.
- **Sub-Bit Quantization:**
  - Multi-Head Latent Attention (MLA) compressed into $E_8$ Gosset minimal root reflections.
  - Voronoi Polytope Codebooks indexing the 240 minimal roots of $E_8$ with zero quantization distortion on orthogonal subspaces.
  - Effective bitrate: **$1.42 \text{ bits/weight}$**.
- **Memory Footprint:** $1.34 \text{ GB}$ total container size on disk and in VRAM.
- **Core Specialization:** Multi-step algebraic geometry, Hodge index invariants, and Lie algebra representation engines.

### 2.3 IMF-70B-PLQ (Polytope Lattice Quantization SOTA)
- **Target File:** `checkpoints/imf_70b_plq_v2.imf`
- **Base Topology:** 80 Layers, 8192 Hidden Dim, 64 Attention Heads, 8 KV Heads (GQA), Rotary Position Embeddings (RoPE).
- **Sub-Bit Quantization:**
  - 24-dimensional Leech Lattice $\Lambda_{24}$ sphere packing codebook (196,560 minimal vectors).
  - 4-bit radial Matryoshka shell scaling per 128-element weight tile.
  - Effective bitrate: **$1.25 \text{ bits/weight}$**.
- **Memory Footprint:** $10.94 \text{ GB}$ VRAM (fits directly on single 16GB RTX 5060 Ti Blackwell GPU without host offloading).
- **Core Specialization:** Deep mathematical dialectics, multi-agent council deliberation, and autonomous code refactoring.

### 2.4 IMF-100B-Leech-MoPE (Mixture-of-Permuted-Experts)
- **Target File:** `checkpoints/imf_100b_leech_mope_v2.imf`
- **Base Topology:** 60 Layers, 64 Routed Experts, 4 Active Experts per token, 7168 Hidden Dim.
- **Sub-Bit Quantization:**
  - Shared foundation trunk: 1.58-bit LittleBit-2.
  - Sparse experts: 0.88-bit Leech24 Lattice projections with $98.4375\%$ activation sparsity.
- **Memory Footprint:** $11.50 \text{ GB}$ VRAM active footprint.
- **Core Specialization:** Cross-domain synthesis spanning pure mathematics, theoretical physics, and low-level kernel compilation.

---

## 3. Weight Conversion & Ingestion Pipeline

To populate these upgraded checkpoints from the high-capacity weights resident on `/run/media/akarta/AI/models/`, the conversion pipeline executes as follows:

```
+------------------------------------+
|  High-Capacity Weights Source      |
|  - Qwen-2.5-72B-SubBit             |
|  - LLaMA-3.3-70B-SubBit            |
|  - DeepSeek-R1-Distill-32B         |
|  - Qwen3-Coder-Next-80B            |
+-----------------+------------------+
                  │
                  ▼
+------------------------------------+
|  Dual-Path LittleBit Factorization |
|  - SVD Orthogonal Decomposition    |
|  - Sign Binarization: U_b, V_b     |
|  - Scale Optimization: h, l, g     |
+-----------------+------------------+
                  │
                  ▼
+------------------------------------+
|  Polytope Lattice Codebook Sieve   |
|  - E8 Gosset Projection (240 roots)|
|  - Leech24 Sieve (196,560 vectors) |
+-----------------+------------------+
                  │
                  ▼
+------------------------------------+
|  Native IMF Container v2 Serializer|
|  - 128-byte Header Alignment       |
|  - 64KB Page-Aligned Data Chunks   |
|  - Lean 4 Proof Certificate Header |
+------------------------------------+
```

### Conversion CLI Invocation:
```bash
# Factorize and ingest 70B model into native IMF2 container
python scripts/upgrade_imf_checkpoints.py \
  --source /run/media/akarta/AI/models/GenerationBeta_WEFT7/qwen-2.5-72b-subbit \
  --output checkpoints/qwen_2.5_72b_reasoning_core_v2.imf \
  --codec ENCODING_LITTLEBIT_2 \
  --rank 64 \
  --num-paths 2 \
  --page-align 65536
```

---

## 4. Verification & Integrity Checklist

Before sealing upgraded `.imf` checkpoints, each model must pass three invariant gates:
1. **Lattice Invariant Gate:** Every 8D weight tile $\mathbf{w}$ satisfies the $E_8$ parity condition $\sum_{i=1}^8 w_i \equiv 0 \pmod 2$.
2. **Cosine Fidelity Gate:** Measured cosine fidelity between reconstructed weights $\widehat{W}$ and source weights $W$ exceeds $0.9845$ in the PLQ-1.58 regime.
3. **CRC32 & Lean Proof Seal:** Container checksum matches the signed header manifest, with formal certificate attached.
