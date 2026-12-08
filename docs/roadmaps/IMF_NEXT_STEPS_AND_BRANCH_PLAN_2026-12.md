# IMF Next Steps, Architecture Plan & Branch Map (2026-12)

**Active Branch:** `feat/symplectic-clutch` (synced with `github/feat/symplectic-clutch`)  
**Branch Policy:** Keep all development isolated on `feat/symplectic-clutch` (do not merge into `main`).

---

## 1. Completed Baseline & Post-Phase-2 Milestones on `feat/symplectic-clutch`

- **Full-Depth vs. Early-Exit `4L x 3` `CodeBPE-4096` (`512d, H=16, seq_len=512 -> 2048`, 10,000 steps)**:
  - Keeping `--mor_exit_thresh 0.0` during training preserved active, specialized MoR router gates **`[0.556, 0.321]`** (`0` training early exits, `eff_rank = 255.02`, `Val PPL 34.93` vs. `35.31` early-exit) and **`2.73x` superior zero-shot `2048`-token extrapolation (`32.59` vs. SDPA `88.82`)**, while enabling inference-only `--mor_exit_thresh 0.40` (`50.7 -> 76.2 tok/s` in `chat_imf.py`).
  - **Architectural Diagnostic**: Because tied-weight `4L x 3` (`34.93`) and collapsed `4L x 1` (`35.31`) converge to nearly identical `ppl_512` (`Train Loss ~ 0.73`), the remaining in-window subword gap to SDPA (`18.96`) is strictly **`d_head = 32` associative state-rank capacity-bound (`H * d_head^2`), not MoR compute-depth-bound**.
- **Hybrid `SAVG + InputDependentCayleyLieChannel` Block (`imf/cayley_lie_channel.py`, 3-Seed Multi-Task)**:
  - Fused $SO(d_h)$ Cayley-Lie parallel associative scan + $O(1)$ streaming `step()` alongside `MultiHeadSAVGLayer` (`--cayley_heads`, `--cayley_d_head`), achieving **`0.9401` on Hard Overwrite-MQAR AND `0.9030` on Non-Abelian $S_5(16)$ (`0.5130` zero-shot on $S_5(32)$)** simultaneously (`savg_only`: `0.9484 / 0.0117`; `cayley_only`: `0.2135 / 0.9336`).
- **Fused SRAM Triton WY Solver + Row-Strip Tensor-Core Inter-Chunk Scan (`imf/savg_wy_chunked.py`)**:
  - Linear $O(T)$ scaling across `T = 1024..8192` with exact 7-input gradient parity and **`5.05x–5.64x` fwd+bwd speedup at `d_head = 128`** (`578.97 ms -> 114.70 ms` compiled, `171.29 ms` eager at `T = 8192`).
- **Quarantined Verifier-Guided Lean-4 SFT + ReST/STaR + `PreVision` Calibration (`scripts/run_mor_lean4_verifier_sft_eval.py`)**:
  - Strict `0` overlap across `260` standalone kernel-verified training traces vs. `LeanBench-30` & `LeanBench-100`; `27/60` (`45.0%`) self-play proofs verified live via `lake env lean --stdin`.
  - Constructive `Core-Lean-12` (`DomainExecutionVerifierRegistry.verify_lean4`): **`1/12 (8.3%) -> 8/12 (66.7%)`** greedy `pass@1`.
  - `LeanBench-100`: unassisted neural greedy `pass@1` **`0/100 -> 7/100`**, `pass@4` **`2/100 -> 9/100`**, closed-loop **`27/100`** (`30/30` on `LeanBench-30`), and `PreVision` calibrated **`accuracy = 0.9500`, `mean_brier = 0.0597` (`7.37x` Brier improvement)**.
- **Physical Packed `FP8` / `INT8` / `INT4x2` Recurrent State (`imf/packed_recurrent_state.py`, `imf_rs/src/lib.rs`)**:
  - Physical GPU tensor storage (`float8_e4m3fn`, `int8`, and per-row `bfloat16`-scaled `uint8` `int4x2`) + Rust C-ABI `imf_pack_state_int4x2` / `imf_packed_int4x2_savg_readout`, cutting `S, A` state bytes `4.0x` (`fp8`/`int8`) and `7.0x` (`int4x2`; `312.0 KiB` total `4L x 3` streaming state in `chat_imf.py`).
- **Test Suite**: **`165 passed`** in Python (`16` test suites) + **`3 passed`** in Rust (`imf_rs`).

---

## 2. Next Phase Roadmap (Phase-3 Scaling & Hybridization)

1. **High-Rank `d_head = 128` WY-SAVG (`H=4..8, d_model=512..1024`) Frontier Run**
   - Exploit the `5.05x–5.64x` `d_head=128` WY Tensor-Core kernel (`--wy_chunked`) to expand per-head associative state capacity `16x` (`32x32 -> 128x128`, `4x` total state floats per layer at equal `d_model`) and test closing the in-window `seq_len=512..2048` `CodeBPE-4096` perplexity gap to SDPA while retaining `O(1)` extrapolation.
2. **Sliding-Window Local Attention (`W=64`) + Global WY-SAVG + Cayley-Lie Hybrid (`Jamba/Gated-DeltaNet-H1` Style)**
   - Pair 1 lightweight `W=64` local sliding-window attention layer (exact short-range subword copy) with 3 `WY-SAVG + CayleyLie` recurrent layers (`O(1)` global associative + non-abelian state) under strict `O(W)` bounded KV memory.
3. **Fused Triton `INT4x2` / `FP8` Recurrent `step()` Kernel for Multi-Batch Serving (`B = 32..256`)**
   - Fuse nibble unpack + `(S + A) @ q` + rank-2 SAVG+Erase write + row-max `bfloat16` repack into a single SRAM Triton `step()` kernel so `B=64` serving avoids intermediate FP32 `[B, H, d, d]` materialization in HBM.
4. **Multi-Round ReST/STaR Expert Iteration & Subgoal Value Critic (`PreVision` Best-First Tree Search) on `LeanBench-100`**
   - Use the calibrated `PreVision` Brier head (`mean_brier = 0.0597`) as a priority-queue node scorer inside 2-ply `unsolved goals` Lean-4 subgoal search and scale quarantined Mathlib traces from `260 -> 2,000+` across 3 ReST rounds.

---

## 3. Branch Plan

| Branch | Purpose | Status | Next Action |
|---|---|---|---|
| `main` | Independent baseline | Isolated | Do not merge `feat/symplectic-clutch` into `main` |
| `feat/symplectic-clutch` | MoR + SAVG + Fused WY `8K` + Hybrid Cayley-Lie + Physical `FP8`/`INT4x2` State + Lean-4 Verifier SFT | Active (`165` Py + `3` Rust tests green) | High-rank `d_head=128` `--wy_chunked` LM scaling, `W=64` local-attn hybrid, and multi-round Lean-4 ReST |
