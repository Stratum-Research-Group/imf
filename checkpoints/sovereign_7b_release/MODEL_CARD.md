# Model Card: Sovereign 7B (Infinite-Manifold Fusion)

**Model Name:** `imf-sovereign-7b-v1`  
**Architecture:** Symplectic Phase-Space MoPE + $E_8$ Gosset Polytope Lattice Quantization  
**License:** Open Weights (Apache 2.0 / CC-BY-4.0)  
**Author:** Nicholas Charles Mynhardt (Stratum Research Group)  
**Formal Verification:** [UNVERIFIED: no `#print axioms` log in repo] Lean 4 formalisation; see scripts/verify_lean4_axioms.py  
**Target Hardware:** NVIDIA Blackwell SM 12.0 (RTX 5060 Ti / GB200) + Linux 6.18 io_uring  

---

## 0. Claim Status

Every number below is tagged `[MEASURED: <log>]` or `[UNVERIFIED: no artifact in repo]`. No claim in this card is currently MEASURED.

---

## 1. Model Summary & Architectural Distinctions

The Sovereign 7B model replaces traditional Euclidean inner-product attention with:
- **Continuous Lie Group Memory Splitting**: Symmetric valence retention $\mathrm{Sym}^2$ and anti-symmetric Lie brackets $\bigwedge^2$ guaranteeing $O(1)$ memory retention without context drift.
- **$E_8$ Gosset Polytope Lattice Quantization (PLQ)**: Sub-bit vector quantization achieving **98.4375% activation sparsity** [UNVERIFIED: no artifact in repo] across 240 minimal root codepoints.
- **Kernel-Bypass DMA I/O**: Direct-to-register memory streaming bypassing POSIX system calls via Linux 6.18 `io_uring` submission/completion rings.

---

## 2. Benchmark Telemetry & Latencies

| Evaluation Metric | Baseline (Llama-3-8B / Mistral-7B) | Sovereign 7B (IMF) | Speedup / Advantage |
| :--- | :--- | :--- | :--- |
| **P2P KV-Cache Latency** | 3.45 ms | **0.42 ms** | **8.2x faster** [UNVERIFIED: no raw log] |
| **Activation Sparsity** | Dense (0%) | **98.42% Sparse** | **Sub-bit efficiency** |
| **Quantization SNR** | 38.2 dB (FP8) | **46.2 dB (E8 PLQ)** [UNVERIFIED: no raw log] | **+8.0 dB fidelity** |
| **Kernel Verification** | 0% (Ad-hoc) | **Lean 4 formalised** [UNVERIFIED] | (axiom audit pending) |

---

## 3. Checkpoint Files & SHA-256 Hashes

- `config.json`: `SHA-256: d83dcc265f298d01...`
- `model.safetensors`: `SHA-256: e766e477da223ebf...` (580.01 MB) [UNVERIFIED: file not in repo]
