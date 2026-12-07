# IMF × arXiv: Verification of the Top-25 List and Integration Plan (2026-12-06)

**Scope and honesty.** Verified by me today against the arXiv API: all 25 IDs/titles/dates of `imf-arxiv-top25-2026-12-05-472f5d1d.txt`, the abstracts of the five 2026 papers on it, and a 14-topic sweep of 2026 arXiv submissions (latest hit: 2026-12-03). **Not done:** no full paper was read (abstract/title only), no paper's claims were reproduced, no IMF code was run or benchmarked, branch contents were read at file-header level only. Evidence tags: **[A]** abstract read, **[T]** title only (weak), **[V]** ID verified only.

---

## 1. Is the old list "the top and the latest"? — No (accurate, but dated)

| Check | Result |
|---|---|
| All 25 IDs resolve, titles and dates match the file | **Yes** (0 missing) |
| The five 2026 entries match what the list says | **Yes** [A] (GDN-2, Preconditioned DeltaNet, MDN, TTT-is-linear-attention, ParaTTT) |
| Is it current to Dec 2026? | **No.** 20/25 are 2020–2025; the newest is 2026-10-28. The file itself says its 2026 search was two queries. |
| Is it complete for 2026? | **No.** The sweep found ~30 directly relevant 2026 papers it misses, including three from 2026-11/12 that map onto IMF's own mechanisms (below). |

**Disposition of the old 25:** keep as *baselines/theory* (they are what reviewers will ask for); do not treat as "latest".

| Keep (baseline/theory) | Demote / caveat |
|---|---|
| 1 GDN, 3 parallel delta rule, 4 DeltaProduct, 5 negative eigenvalues, 8 Titans, 13 test-time regression, 14 Longhorn, 16 GLA, 17 Zoology, 18 Based, 19 Reversal Curse, 23 QuIP#, 24 QTIP, 25 NestQuant | **21 FlashAttention-3** and **22 ThunderKittens**: Hopper-oriented (as I understand FA3). The 2026 GC-MoE-on-SM120 abstract states SM120 exposes block-scaled tensor cores only via warp-level `mma.sync`, so FA3's techniques likely transfer poorly to your Blackwell SM120 target. |
| 2 GDN-2, 6 Preconditioned DeltaNet, 7 MDN: still valid but now one of ~35 delta-rule variants in 2026 | 9 ATLAS, 10 TTT, 11, 12: watch only; the 2026 TTT literature is mostly vision/robotics and not on your critical path |
| 15 Log-Linear Attention, 20 Hopfield: keep; add the newer capacity papers below | |

---

## 2. Revised shortlist by branch (additions are 2026)

### Core / SAVG (symmetric + antisymmetric memory, Triton kernel)
| ID | Date | Why it fits | Action | Ev. |
|---|---|---|---|---|
| **2611.17162** Symmetry in Time: representation theory of linear recurrent memory | 2026-11-12 | Argues diagonal (commuting) SSMs record *which* inputs occurred but not their *order*, and fixes state-tracking via representation theory. Directly tests SAVG's antisymmetric/non-commuting claim | **Top priority read + replicate the failure/fix on your layer** | [A] |
| **2605.22791** GDN-2 (erase/write decoupled) | 2026-05-21 | Closest published analogue of a split memory-edit | Implement as ablation vs SAVG split | [A] |
| **2611.34051** KDA+: recurrent state instability | 2026-11-25 | Traces GDN-2 long-context training failures to an asymmetry between reading and modifying the state; relevant to dual-decay stability | Read; add as stability test | [A] partial |
| **2611.01940** ReWY | 2026-11-01 | Delta-rule backward from 7 to 3 matmuls; a route to a Triton backward replacing SAVG's PyTorch backward | Prototype after baselines | [A] |
| **2611.36424** cuDNN Linear Attention (Mamba-2, GDN, KDA, GDN-2 kernels) | 2026-11-26 | Ready, optimized baseline kernels to benchmark SAVG against | Use as the speed/accuracy reference | [A] |
| **2609.16183** Anatomy of associative recall in fixed-state recurrences | 2026-09-14 | Matched-state decomposition: a short causal conv dominates recall (~+0.5) — comparisons without it are confounded | **Adopt as the eval protocol** (control conv, state budget, decay) | [A] |
| 2611.03101 Diagonal Equivalence in SSMs | 2026-11-04 | Classifies when diagonal SSMs are equivalent | Reference | [A] partial |

### `feat/symplectic-clutch` (Padé-2 Cayley transition, E8 snap, Leech24, Lean waves, drafters)
| ID | Date | Why it fits | Action | Ev. |
|---|---|---|---|---|
| **2609.24797** Complex KDA | 2026-09-21 | Shows delta-rule + a reflection realizes 2D rotations without raising rank; same expressivity target as your Cayley rotor | Compare expressivity and cost to clutch | [A] |
| 2502.10297 DeltaProduct, 2411.12537 neg. eigenvalues, 2611.17162 | — | Orthogonal/Householder transitions and when they enable state tracking | Keep | [A] |
| **2610.31412** SQuAT: spherical lattice VQ-QAT | 2026-10-22 | Lattice VQ-QAT scaled to billion-param LLMs with shape/gain STE; the nearest published peer to your E8 PLQ QAT | **Head-to-head at equal bits** | [A] |
| **2610.15384** E8 Lattice Key Quantization (KV cache) | 2026-10-11 | E8 used for 2-bit keys | Compare; possibly reuse idea for state | [A] |
| **2611.22019** Computed Permutation Trellis Coding | 2026-11-17 | Near-optimal quantization with a tiny decoder; QTIP-successor-style | Add to the quantization comparison | [A] |
| 2406.11235 QTIP, 2402.04396 QuIP# | — | Standing comparators | Keep | [V] |
| **2609.04098** NVFP4 for Gated DeltaNet; **2610.39418** LinQuant | 2026-09/10 | Quantizing the *recurrent state/gates*, not just weights — relevant to a hybrid built on your state | Read; test state quantization | [A] |
| **2611.16219** GC-MoE on SM120 | 2026-11-12 | Warp-level FP8×FP4 block-scaled MMA on SM120 (your GPU class; your `.cu` headers target RTX 5060 Ti / SM 12.0) | Use for kernel design | [A] |
| 2611.09048 LeanDojo-v2, 2611.16433 daVinci-Prover, 2611.22103 "From Sorry to QED" | 2026-11 | Relevant to your Lean prover waves | Survey only | [T] |
| 2612.02985 LinearSpec | 2026-12-02 | Drafts from a hybrid model's recurrent state; but evaluated on VLMs | Low priority; check applicability to your drafters | [A] |

### `feat/holographic-llm` (HRR + complex scan + Golay ECC + MERA)
| ID | Date | Why it fits | Action | Ev. |
|---|---|---|---|---|
| **2612.00773** PheromoneLM | 2026-12-01 | Matrix associative memory + *higher-order vector-symbolic binding*, 3.11 MiB fixed streaming state, passkey recall; the closest current peer to HRR memory | **Top priority read; reproduce the passkey probe against HRR** | [A] |
| **2612.00075** Above the Critical Load | 2026-11-30 | Capacity limits of saturated linear associative memory; gives a theory to hold HRR capacity claims against | Read; compare to Hopfield (20) | [A] |
| **2606.18324** Why SWAVE may not be all you need (complex-valued recurrent LM retrospective) | 2026-06-16 | Negative-results retrospective on a complex-valued recurrent LM | **Must read before claiming complex-scan advantages** | [A] partial |
| **2605.05838** MDN | 2026-05-07 | Complex-conjugate eigenvalues from momentum, chunkwise parallel | Compare to complex diagonal scan | [A] |
| **2608.28334** Real-valued hyperdimensional sequence rep. | 2026-08-28 | Binding/shift-equivariance without complex arithmetic | Reference for HRR binding choice | [A] |
| **2607.17419** Kernelized Linear Attention (symmetric cones) | 2026-07-19 | Casts recall as spherical packing: relevant to your Leech/E8 capacity arguments | Read | [A] |
| 2506.04761 Log-Linear, **2611.18974** Bilateral Log-Linear | 2025/2026-11 | State that grows with length vs HRR's O(1) limit | Keep + add | [V]/[T] |
| 2611.30785 PVFormer (hyperbolic) | 2026-11-23 | Possibly relevant to MERA/Poincaré bulk | Check later | [T] |

---

## 3. Plan

### Phase 0 — Shared foundations (1–2 wks)
1. **One eval harness for all three lines.** MQAR per Zoology, plus the *matched-state + conv-controlled* protocol from 2609.16183; NIAH; Reversal Curse. Fixed seeds (≥3), report mean ± CI. Existing `benchmarks/legacy_benchmarks/*` and `scripts/benchmark_clutch_long_context_mqar.py` use different setups (clutch: T=258, vocab 128) and are not comparable as-is.
2. **Port the PCA spectral monitor** (built this session, currently clutch branch only) to the holographic branch; HRR superposition is where collapse would appear.
3. **Branch hygiene.** The holographic branch shows ~609k inserted lines against main (likely data artifacts — unverified): audit and move large files out before any merge. Decide the merge order before experiments depend on it.
- *Gate:* identical harness runs on all three branches and reproduces each branch's existing headline numbers within noise.

### Phase 1 — Baselines (2–3 wks)
GDN, KDA/GDN-2 (use cuDNN kernels where possible), Titans at **matched parameters and state size**; run them in the Phase 0 harness against SAVG, clutch and HRR. Include the conv-ablation control from 2609.16183.
- *Gate (go/no-go for any "we improve" claim):* IMF line beats the matched baseline on the primary recall metric with non-overlapping CIs; otherwise the claim is withdrawn or rephrased.

### Phase 2 — Branch hypotheses (parallel, 3–6 wks)
| ID | Branch | Hypothesis | Test | Kill criterion |
|---|---|---|---|---|
| H1a | Core | Antisymmetric part helps relation *direction* (A→B vs B→A; reversal-style recall) | Reversal-curse / directional MQAR, antisym on/off at matched state | No gain over symmetric-only |
| H1b | Core | **Theory predicts NULL:** the SAVG transition is a fixed scalar decay, so temporal order/group composition is not tracked (see §6) | S5-style composition tasks per 2611.17162 protocol; expect chance on non-abelian tasks | If it unexpectedly tracks, re-examine the theory application |
| H2 | Core | Decoupled erase/write improves recall at matched state | GDN-2-style gate in SAVG | ≤ noise |
| H3 | Core | ReWY-style backward cuts Triton backward cost | Kernel micro-benchmark + gradient parity tests | No speedup or parity fails |
| H4 | Core (LieSSM/omni-block), **not** the clutch | An input-dependent rotation (Complex-KDA/DeltaProduct-style, or quaternion channel) in the SO(d_h) SSM adds state tracking that the fixed rotator lacks. *(Re-scoped: the clutch couples representation tiers per token; it is not a temporal recurrence — see §6.)* | State-tracking tasks incl. code tracking; cost per token | No tracking gain, or cost not justified |
| H5 | Clutch | E8 PLQ QAT is competitive at equal bits | Same model, same data: vs SQuAT, QTIP, CPTC; ppl delta + latency | Behind QTIP/SQuAT at equal bits |
| H6 | Clutch | State quantization (LinQuant/NVFP4-GDN ideas) holds quality | Quantize recurrent state/gates | Quality drop beyond tolerance |
| H7 | Holo | HRR capacity follows theory; where it saturates | Capacity-vs-state curves vs Hopfield / critical-load | Saturates far below theory |
| H8 | Holo | Complex diagonal scan beats real GDN at matched state | Matched baseline; read SWAVE retrospective first | No gain over real-valued |
| H9 | Holo | Golay ECC denoiser helps under noise beyond plain redundancy | Noise sweep vs simple repetition code | No gain |
| H10 | Holo | Ordered binding via cyclic-shift permutations (PheromoneLM-style n-gram cues) improves recall where circular convolution alone is commutative | Add shifted-key binding to HRR; passkey + repeated-token probes | No gain |
| H11 | All three | No erase/overwrite mechanism → weak on value-update tasks; a GDN-2-style erase fixes it | MQAR variant with overwritten keys, matched state | Already strong without erase |
| H12 | Core (LieSSM) | Skew-symmetric memory loses the component of v parallel to k at readout; matters when k,v are correlated | Correlated-pair recall; compare to non-skew outer-product write | Loss negligible on real data |

### Phase 3 — Integration decisions (1–2 wks)
Merge only what passes its gate. Write one results table (hypothesis, metric, baseline, CI, verdict) into `docs/` and make the main-branch README claims match it. Update/withdraw any paper claims that fail.

---

## 4. Risks and limits
- **Preprint risk:** the 2026 papers are unreviewed preprints; some titles/abstracts are strongly worded. Check code and ablations before adopting.
- **Search coverage:** sweep capped at the 60 most recent hits per topic, so for dense topics (FP4, speculative decoding, MoE) it only reaches back to ~Nov 2026; older 2026 work in those topics is **not** listed. Keyword queries can miss relevant papers; no citation counts were available.
- **Weak evidence rows:** items tagged [T] are title-only; do not act on them until the abstract is read.
- **"Drastically improve" is not promised.** Relevance here means similar mechanism, not demonstrated gain.
- **Not measured:** branch test status; whether the holographic branch's size is data or code; SM120 specifics of IMF's existing kernels beyond file headers.

## 5. Decisions needed from you
1. Priority among the three lines if GPU time is limited.
2. Whether the Phase 1 gate (matched baselines, CI-separated win) is the bar for public claims.
3. Whether to start with the two Dec-2026 reads (2612.00773, 2611.17162) as the first deliverable.

---

## 6. Deep read results (2612.00773, 2611.17162) and IMF-grounded corrections (2026-12-06)

Full texts of both papers were read via arXiv HTML (not just abstracts); proofs were **not** checked and no code from either paper was run. IMF facts below come from reading the named source lines; none were benchmarked.

### 6.1 What the two papers actually show
- **2611.17162 (Symmetry in Time).** Claim: a linear SSM tracks a group at every length exactly when that group is a quotient of the group generated by its transition matrices; diagonal real/complex SSMs therefore track only commutative groups. HyperSSM adds quaternion channels, solves group tasks exactly with ≤5 state numbers, generalizes 25× past training length. Evidence is **synthetic group tasks plus gyroscope/qubit/protein regression**; no language-model perplexity (the word does not appear). The authors list "does it help large hybrid LMs" as the main open question. Code: github.com/anifshikder/HyperSSM (not run by me).
- **2612.00773 (PheromoneLM).** 89.6M params, 3.11 MiB streaming state, ridge-regression memory with Gram-based discounting, higher-order VSA keys from cyclic shifts plus fixed QR-orthogonal lifts, chunked affine scan whose parallel and streaming paths agree numerically. **Caveats:** evidence is 30 passkey cases in-window (stage 5 *trains on passkeys*), plus 3 depths × 2 languages beyond it, one outcome per cell; English extrapolation fails at 2,048 tokens; no baseline models; 1.77 MB of the 3.27 MB state is convolution history, so "fixed state" is mostly the conv. Useful as a probe protocol and design source, **not** as evidence of superiority.

### 6.2 Grounded findings about IMF (all from code, verified where marked)
1. **All three temporal recurrences have input-independent, commuting transitions.** SAVG: scalar `gamma_s/gamma_a` constants (`triton_savg_kernel.py`); HRR: `state = gamma * state @ rotor + bound` with a learned but fixed Cayley rotor (`holographic_hrr_layer.py`, holographic branch); LieSSM: fixed `U = exp(Δt·A_0)` (`continuous_lie_ssm.py`). Only the *write* is input-dependent. Under the 2611.17162 analysis these are LTI-like (powers of one matrix commute), so non-abelian state tracking is not expected from the transition. Stacking depth and nonlinear readout can still add capacity (the paper notes depth helps up to solvable groups); this application of the theorem is my reading, unproven here.
2. **The clutch is not a temporal recurrence.** `SymplecticCayleyClutch.forward(h_high, h_low)` is a per-token Cayley step coupling two representation tiers with a per-token gate. Complex-KDA/DeltaProduct/HyperSSM comparisons therefore belong to the **LieSSM/omni-block**, not the clutch. The earlier H4 was mis-scoped and is now corrected above.
3. **SAVG at equal decay is plain linear attention.** `sym_inc + anti_inc = u vᵀ` exactly, so the symmetric/antisymmetric split changes behavior only through `gamma_s ≠ gamma_a` (a two-timescale decay), not through extra expressivity.
4. **LieSSM memory is skew-symmetric.** The write is `v kᵀ − k vᵀ` and `U M Uᵀ` preserves skew-symmetry, so `⟨Mk, k⟩ = 0`. Numerically (d=64, random unit k,v, single write, best case): recall cosine 0.992 vs 1.000 for an outer-product write, exactly 1.000 when v ⟂ k, and `|⟨Mk,k⟩|` ≤ 9e-8. The effect is mild for near-orthogonal vectors; it grows when k and v correlate. Whether learned projections avoid it is empirical (H12).
5. **No erase/overwrite in any of the three.** No delta rule, no input-dependent decay (HRR `gamma` and SAVG `gamma` are parameters). Expect weakness on value-update tasks; PheromoneLM trains overwrites explicitly (H11).
6. **HRR layer binds by circular convolution, which is commutative**, and the layer file has no shift/permutation to encode order. The holographic branch's RoPE commit may cover position elsewhere (not checked). PheromoneLM's cyclic-shift keys are a cheap fix to test (H10).

### 6.3 Immediate next steps (ordered, each small)
1. Add the **S5 / non-abelian composition probe** and the **overwrite-MQAR variant** to the Phase 0 harness; run SAVG, LieSSM, HRR and a GDN baseline. These two probes test findings 1 and 5 directly and cheaply.
2. Add a **correlated-pair recall** test for the LieSSM (finding 4).
3. Prototype **shift-bound keys** in the HRR layer (finding 6) on the holographic branch only.
4. Only then consider quaternion/rotation channels (H4) — the experiment in 1 decides whether it is needed.

### 6.4 What this section does not establish
No claim here says IMF lines are worse than any baseline; those are hypotheses for Phase 1. The theory application in 6.2(1) is unverified, and both papers are single-source preprints.

---

## 7. Probe round 1 results (2026-12-06) — harness `benchmarks/probes/`, raw data `benchmark_results/probe_results.json`

Setup: one memory layer (d_model 64, 1,000 steps, batch 64, AdamW 2e-3, GPU), final-answer supervision, 3 seeds, mean ± sd. GDN is a **reference implementation written for this probe** (not the official kernels). SAVG uses the repo's PyTorch reference scan; Lie = `ContinuousLieGroupSSM`; HRR = branch `feat/holographic-llm` layer with its own fused Triton scan, loaded read-only via `git show`. State sizes are **not matched** (floats/sequence: GDN 1024, SAVG 968, Lie 1024, HRR 128, none 0).

| Layer | Z60 abelian (train acc) | S5 length-6 (train acc; chance 0.008) | Overwrite-MQAR acc (chance 0.0625) |
|---|---|---|---|
| none (control) | 0.116 | 0.062 | 0.062 |
| GDN ref | 1.000 | 0.180 ± 0.015 | 0.268 ± 0.006 |
| SAVG | 0.998 | 0.191 ± 0.021 | 0.211 ± 0.003 |
| Lie SSM | 1.000 | 0.459 ± 0.007 | 0.265 ± 0.010 |
| HRR | 1.000 | 0.718 ± 0.062 | 0.271 ± 0.004 |

### What this does and does not show
- **Harness sanity: passes.** Every memory layer solves the abelian control in training; the no-memory control does not.
- **Length extrapolation columns are not diagnostic.** Even the abelian control scores ~0 at lengths 12 and 24 for every layer (models trained at one length learned length-specific solutions). These columns cannot support or refute the state-tracking theory and must not be cited.
- **S5 at fixed length 6 does not test group tracking.** With 3 generators there are only 3^6 = 729 sequences; a layer that merely records ordered content (e.g. position-dependent rotation phases in HRR/Lie) can solve it by lookup. The ordering HRR > Lie > SAVG ≈ GDN > none is **an observation, not an explanation**; it is consistent with, but does not demonstrate, order-recording via rotations.
- **Prediction H1b ("no non-abelian tracking") is untested, not refuted.** The needed test is variable-length training with longer test lengths (identity-padded), which also must pass on the abelian control to count.
- **H11 (erase helps overwrite) is not supported at this budget.** GDN with erase (0.268) is indistinguishable from HRR (0.271) and Lie (0.265), which have none; all four are far from solved, so the models are likely undertrained. Overwritten-key accuracy exceeding single-write accuracy (0.28 vs 0.17 for GDN/Lie/HRR) is the opposite of the naive prediction, but only 14% of queries are single-write and a recency heuristic may confound it. Inconclusive.
- **SAVG is behind the others on MQAR (0.211 vs ~0.27)** under this setup; one config, one budget, state not matched, so no claim beyond "worth investigating".

### Item 3 (Lie readout) — exact, tested
For a single skew write and read with q = k, cos(Mk, v) = sqrt(1 − ρ²) exactly (ρ = cos(k,v)): 1.000, 0.954, 0.714, 0.312 for ρ = 0, 0.3, 0.7, 0.95; the plain outer-product write recalls v exactly. Verified in `tests/test_probe_harness.py` (14 tests passing). Whether this matters in a trained model is still open (H12).

### Required fixes before round 2 (otherwise results stay inconclusive)
1. S5/cyclic: train on mixed lengths with identity padding; test beyond the training maximum; require the abelian control to extrapolate or discard the column.
2. MQAR: train to convergence or reduce difficulty (fewer writes/keys) until at least one layer solves it; then scale up.
3. Match state size (or sweep it) before comparing layers; report parameters.
4. Add GDN-2-style erase/write separation if H11 is to be tested properly.

---

## 8. Probe round 2 (2026-12-06) — corrected harness, matched state

**Harness corrections vs round 1** (round-1 MQAR conclusions in §7 are superseded):
1. *Two-token MQAR was structurally unfair.* Key and value were separate tokens, so a single memory layer (k and v both projected from the same token) could not bind them without a short causal convolution (the confound named in 2609.16183). Round 2 uses **pair tokens** (one token = key+value), removing the confound.
2. Matched state ≈ 512 floats per layer (GDN 484, SAVG 512, Lie 512, HRR 512); parameters differ and are reported — the HRR layer has **1.4M** parameters vs 17–40k for the others, a confound that cannot be removed without changing its layer.
3. Group probes now use **per-position running-state supervision** (train length 16, test 16/32/64).
4. Added ablations: `gdn_noerase` (delta-rule subtraction removed), `gdn2` (my simplified erase/write-separated variant, not the paper's code), `savg_fast` (γ = 0.90/0.80 instead of the repo's 0.999/0.990).
Raw data: `benchmark_results/probe_round2_*.json`. 3 seeds, 2,000 steps (MQAR) / 1,200 steps (tracking), mean; sd ≤ 0.03 unless noted. Query is uniform over distinct written keys; ~71–72% of queries hit a rewritten key.

### Overwrite-MQAR with pair tokens (chance 0.0625). Cells: overall (overwritten-key / single-write)
| Layer | Easy: 6 writes, 3 keys | Hard: 12 writes, 6 keys |
|---|---|---|
| none | 0.064 | 0.065 |
| GDN ref (erase) | **0.993** (0.995 / 0.990) | **0.984** (0.986 / 0.979) |
| GDN-2-style (erase+write gates) | **0.993** (0.994 / 0.991) | **0.994** (0.994 / 0.994) |
| GDN, erase removed | 0.894 (0.893 / 0.894) | 0.825 (0.801 / 0.883) |
| SAVG (repo γ 0.999/0.990) | 0.594 (0.451 / 0.972) | 0.592 (0.450 / 0.935) |
| SAVG, faster decay (γ 0.90/0.80) | 0.798 (0.735 / 0.963) | 0.816 (0.793 / 0.871) |
| Lie SSM | 0.763 (0.739 / 0.827) | 0.652 (0.597 / 0.787) |
| HRR (1.4M params) | 0.564 (0.644 / 0.352) | 0.317 (0.370 / 0.189) |

### Per-position tracking, final position at length 16 (train length 16; Z60 chance 0.017, S5 chance 0.008)
| Layer | Z60 abelian control | S5 non-abelian |
|---|---|---|
| none | 0.000 | 0.009 |
| GDN / GDN-2-style / SAVG | 0.036 / 0.124 / 0.077 | 0.007 / 0.011 / 0.007 |
| Lie SSM | **0.613 ± 0.172** | 0.008 |
| HRR | **0.725 ± 0.034** | 0.024 |
At lengths 32 and 64 the final-position accuracy is ≤ 0.044 for **every** layer on **both** tasks, including the abelian control.

### Hypothesis status after round 2
- **H11 (erase / overwrite): supported, and partly decomposed.**
  - Erase matters: GDN with erase vs without = 0.993 vs 0.894 (easy), 0.984 vs 0.825 (hard).
  - But SAVG's weakness is **mostly its slow decay, not only missing erase**: overwritten-key accuracy 0.451 → 0.735 (easy) / 0.450 → 0.793 (hard) from changing γ alone, to roughly the no-erase GDN level on the hard setting (0.816 vs 0.825). A remaining gap to erase-GDN (0.99) is consistent with erase being needed for the rest.
  - GDN-2-style gates give no measurable gain over plain GDN on this task.
  - Caveat: SAVG's γ values are repo defaults for long retention; faster decay will trade away long-range retention — not tested here.
- **H12 (skew readout loss): suggestive only.** Lie single-write accuracy 0.83/0.79 is below the outer-product models (0.98–0.99), consistent with the formula in §7, but the Lie layer also differs in rotation and projections; not isolated.
- **H1b (no non-abelian tracking): weakly consistent, not established.** Rotation-based layers learn the abelian control in-distribution (Lie 0.61, HRR 0.73) while none exceeds chance on S5 (≤ 0.024). But (a) no layer extrapolates even the abelian control, so none demonstrates real tracking; (b) the decay-based layers do not solve the control either (≤ 0.12), (c) S5 has more classes and may simply need more training. This is **not** a validation of the representation-theory claim.
- **H10 (shifted binding) and the HRR results:** HRR is weakest on MQAR and its single-write accuracy is *below* its overwritten accuracy (0.35 vs 0.64 easy), which is unexplained; not diagnosed.
- **H1a, H2–H4, H7–H9:** untested.

### Remaining limits
Single small layer, 1–2k steps, synthetic tasks; parameters unmatched (HRR); GDN/GDN-2 are my reference implementations; MQAR numbers could still change with longer training or tuned learning rates. Do not cite these as evidence about the repo's full models.

### Suggested next steps
1. Tune SAVG decay (learned, input-dependent γ) and re-run; this is the cheapest actionable result.
2. Longer training for the tracking probes (and a smaller abelian control, e.g. Z12) so the control is actually solved before reading S5.
3. Diagnose the HRR single-write anomaly (capacity vs binding noise) before any HRR claim.

---

## 9. SAVG decay tuning (2026-12-06) — probe-only, raw data `benchmark_results/probe_round3_savg_{hard,ret}.json`

Same protocol as §8 (pair-token MQAR, state ≈ 512 floats, 2,000 steps, 3 seeds). Two settings: **hard** = 12 writes / 6 keys (~71% of queries hit a rewritten key); **ret** = 12 writes / 12 keys (~42% rewritten; more retention pressure). `savg_learn` is a **probe-only** SAVG variant with input-dependent γ_s and γ_a (sigmoid of a linear map, initialised at 0.95/0.90, +130 parameters); its scan equals `pytorch_reference_savg_scan` when γ is constant (unit-tested). Overall accuracy (overwritten-key / single-write):

| Layer | Hard | Ret |
|---|---|---|
| SAVG repo default γ 0.999 / 0.990 | 0.592 (0.450 / 0.935) | 0.771 (0.492 / 0.971) |
| SAVG γ 0.95 / 0.90 | 0.749 (0.672 / 0.933) | **0.862** (0.723 / 0.962) |
| SAVG γ 0.90 / 0.80 | **0.816** (0.793 / 0.871) | 0.848 (0.803 / 0.880) |
| SAVG γ 0.80 / 0.60 | 0.763 (0.807 / 0.656) | 0.685 (0.755 / 0.634) |
| SAVG γ 0.70 / 0.50 | 0.677 (0.748 / 0.504) | 0.541 (0.654 / 0.460) |
| **SAVG learned input-dependent γ** | **0.826 ± 0.004** (0.811 / 0.862) | **0.876 ± 0.007** (0.781 / 0.944) |
| GDN, erase removed | 0.825 (0.801 / 0.883) | 0.874 (0.770 / 0.949) |
| GDN reference (erase) | 0.984 (0.986 / 0.979) | 0.978 (0.972 / 0.983) |

### Findings
- **Constant decay is a retention/recency trade-off and its optimum depends on the task.** Faster decay raises rewritten-key accuracy but steadily lowers single-write accuracy (ret: 0.971 → 0.460 across the sweep). Best constant pair: 0.90/0.80 on hard, 0.95/0.90 on ret. The repo defaults (0.999/0.990) are the worst or near-worst on both tasks here.
- **Input-dependent decay is best or tied-best on both settings without per-task tuning** (0.826 / 0.876) and lands on the level of GDN with erase removed (0.825 / 0.874), at +130 parameters. It does **not** close the gap to GDN with erase (0.984 / 0.978): about 0.16 (hard) and 0.10 (ret) remain, consistent with erase being needed for the rest (§8).
- **Overwritten vs single-write**: learned decay keeps single-write accuracy high (0.86 / 0.94) while repairing overwritten keys (0.81 / 0.78), i.e. it avoids the trade-off the constant sweep shows.

### Caveats
- Synthetic tasks, one small layer, 2,000 steps; learned-decay initialisation (0.95/0.90) not ablated; retention beyond ~12 tokens not tested, so the long-context cost of faster decay is **unmeasured** and the repo's slow γ may exist for good reasons.
- The Triton kernels use γ as `constexpr` with an analytic backward; input-dependent γ would need a kernel and backward change (not done; probe-only code lives in `benchmarks/probes/models.py`).
- Parameters (+130) and state are matched; GDN remains my own reference implementation.

### Recommended next steps
1. Evaluate input-dependent γ for SAVG on a long-context retention probe (e.g. distances ≥ 256) before changing anything in the repo.
2. If it holds, extend `triton_savg_kernel.py` (forward + analytic backward) to per-token γ, with a gradient-parity test against the PyTorch reference.
3. Separately consider an erase term (the remaining gap to GDN).

---

## 10. Long-distance retention ("needle") — completes the SAVG decay question (2026-12-06)

Raw data: `benchmark_results/probe_round4_needle_{a,b}.json`. Task: one key→value pair token (the needle), then D filler pair tokens on *other* keys, then the query key; label = needle value; no key is ever rewritten, so this isolates retention over distance. Train on D ∈ [2, 64] with a curriculum (max distance grows 8 → 64 over 70% of 3,000 steps; **without the curriculum even the GDN reference stayed near chance — an earlier attempt, discarded**); test at D = 8, 32, 64 and **128 (beyond training)**. 3 seeds, batch 32, state ≈ 512 floats. Accuracy (chance 0.0625); sd in brackets:

| Layer | D = 8 | D = 32 | D = 64 | D = 128 (extrapolation) |
|---|---|---|---|---|
| SAVG repo default γ 0.999 / 0.990 | 0.872 (.064) | 0.825 (.058) | 0.714 (.017) | 0.361 (.016) |
| SAVG γ 0.95 / 0.90 | 0.487 (.069) | 0.365 (.021) | 0.106 (.024) | 0.057 (.007) |
| SAVG γ 0.90 / 0.80 | 0.297 (.036) | 0.118 (.018) | 0.065 (.008) | 0.066 (.009) |
| **SAVG learned input-dependent γ** | **0.893 (.033)** | **0.839 (.014)** | **0.765 (.035)** | **0.534 (.026)** |
| GDN reference (erase) | 0.911 (.056) | 0.878 (.059) | 0.819 (.076) | 0.719 (.103) |
| GDN, erase removed | 0.936 (.020) | 0.927 (.035) | 0.878 (.044) | 0.670 (.033) |

### Findings
- **The cost of fast constant decay is now measured and it is severe.** The constants that looked best for overwrite in §9 (0.90/0.80, 0.95/0.90) lose the needle quickly (≤ 0.37 at D = 32, chance by D = 64–128). The repo's slow defaults are a legitimate retention choice; an "overwrite-friendly" constant decay is **not** a free improvement.
- **Learned input-dependent γ avoids the trade-off in both task families.** Retention: equal to the default at short distance (differences within the seed spread), higher at D = 64 (0.765 vs 0.714, marginal given sd) and clearly higher beyond the training range (0.534 vs 0.361 at D = 128; sd ≈ 0.02). Overwrite (§9): 0.826 / 0.876 vs 0.592 / 0.771. So on every synthetic test in this plan, it is at least as good as the repo default and better on overwrite and extrapolated retention.
- **GDN remains stronger at the longest distance** (0.67–0.72 vs 0.53 at D = 128). Erase makes no difference for pure retention here (no rewrites), as expected.
- **Seed variance is large** (GDN up to ±0.10 over 3 seeds): differences at D ≤ 64 between SAVG-learned, SAVG-default and GDN are **not** established; only the large gaps (fast constants; D = 128 default vs learned) are.

### Caveats
Synthetic tasks, one small layer, 3 seeds, 3,000 steps with a curriculum; maximum tested distance 128 (long-context behavior beyond that is unknown); learned-γ initialisation not ablated; the Triton kernel is unchanged.

### Updated recommendation (replaces §9 steps)
1. **Prototype per-token (input-dependent) γ in `triton_savg_kernel.py`** — forward and analytic backward — with a gradient-parity test against `benchmarks/probes/models.py::SAVGLearnedGamma.scan` and against `pytorch_reference_savg_scan` for constant γ. This is the one change supported by every measurement here; do **not** simply lower the constant γ.
2. Then re-run §8–§10 on the real kernel, plus a probe at distances ≥ 512.
3. Treat erase (the remaining gap to GDN on overwrite) as a separate, later experiment.

---

## 11. Per-token-decay SAVG kernel and long-distance retention (2026-12-06, overnight)

### 11.1 What was built (additive; nothing existing was modified)
- **`imf/savg_pertoken_gamma.py`** — SAVG scan with **input-dependent decays** `gs_t, ga_t` of shape `[B, T]`: a PyTorch reference, an exact analytic backward (including `dL/dgs_t = <adj_S_t, S_{t-1}>` and `dL/dga_t = <adj_A_t, A_{t-1}>`), and fused Triton forward + backward kernels with an autograd wrapper `savg_scan_pertoken(U, V, Q, g, gs, ga)`. `triton_savg_kernel.py`, `FusedSAVGLayer`, `multihead_savg.py` and `imf/__init__.py` are **untouched**; `FusedSAVGLayer` still uses constant γ.
- **`tests/test_savg_pertoken_gamma.py` — 12 tests, all passing on this machine (GPU tests ran, none skipped):** constant-γ equals the repo's reference scan; analytic backward equals torch autograd in float64 to 1e-9 including γ gradients; the first-step γ gradients are exactly zero; Triton forward and backward match the reference and analytic backward for D = 5, 22, 32 (non-power-of-two sizes exercise the masking); with constant γ the new Triton kernel matches the **original** Triton kernel in forward and backward.
- Inside the probe net, python-loop vs kernel logits differ by 3e-7 and parameter gradients by 4e-8 (gradient scale 8e-2); forward+backward at T = 66, B = 32 takes **96 ms (loop) vs 1.5 ms (kernel)**, which is what made the long-distance runs below feasible.
- Total tests run for this work stream: 35 (probe harness 23 + kernel 12), all passing. The full repository test suite was **not** run.

### 11.2 Long-distance retention (needle), distances up to 512
Train on D ∈ [2, 256] with a distance curriculum, 20,000 steps, batch 32, state 512, 3 seeds; test at 32 / 128 / 256 / **512 (beyond the training maximum)**. A first attempt with 3,000 steps stayed at chance for both layers (not learnable at that budget) and was discarded. Accuracy (chance 0.0625), sd in brackets:

| Layer | D = 32 | D = 128 | D = 256 | D = 512 (extrapolation) |
|---|---|---|---|---|
| SAVG repo default γ 0.999 / 0.990 (repo Triton kernel) | 0.965 (.040) | 0.908 (.048) | 0.580 (.054) | 0.246 (.024) |
| **SAVG learned per-token γ (new Triton kernel)** | **1.000 (.000)** | **0.992 (.006)** | **0.943 (.023)** | **0.687 (.059)** |

### 11.3 Reading
- With enough training, per-token decay is **clearly better than the repo's constant decay at long range**: +0.36 at D = 256 and +0.44 at D = 512, with seed spreads of 0.02–0.06. Together with §9–§10 it is now at least as good as the default on every synthetic test here and better on overwrite, mid/long-range retention and extrapolated distance.
- Limits: synthetic tasks; one small layer (D_state = 16, ~27k parameters); 3 seeds; distances ≤ 512; learned-γ initialisation (0.95/0.90) not ablated; **no GDN reference at this range** (the python-loop reference is too slow), so the gap to GDN at long range is unmeasured; the result says nothing about full-scale language-model quality.

### 11.4 Not done / decisions for you
1. `FusedSAVGLayer` and `MultiHeadSAVGLayer` still call the constant-γ kernel. Switching them (e.g. a `per_token_gamma` option with the same checkpoint-compatible defaults) edits tracked core files, so it was left for your decision.
2. No ablation of the γ-head initialisation or of per-head vs per-channel decay.
3. Streaming step kernel (`_savg_step_kernel`) has no per-token variant yet.
4. Erase (remaining gap to GDN on overwrite) remains a separate experiment.

---

## 12. Layer wiring, streaming kernel, and erase experiment (2026-12-07)

### 12.1 Implemented (opt-in; defaults and existing checkpoints unchanged)
- **`FusedSAVGLayer(..., per_token_gamma=False)`** in `triton_savg_kernel.py` and **`MultiHeadSAVGLayer(..., per_token_gamma=False)`** in `multihead_savg.py`. Off (default): no new parameters, identical `state_dict`, identical constant-γ path (0.999 / 0.990). On: a `gamma_head` Linear gives input-dependent `gs_t, ga_t = sigmoid(...)` (per head for the multi-head layer), initialised near 0.95 / 0.90 (the probe initialisation; arguments `init_gamma_s/a`), and both the scan and `step()` use the per-token kernels. The `gamma_s/gamma_a` arguments and the `step(gamma_s=..., gamma_a=...)` arguments are ignored in per-token mode.
- **`savg_step_pertoken`** (Triton step kernel with per-row decays, torch fallback) in `imf/savg_pertoken_gamma.py`; any D supported. `make_gamma_head` helper shared by both layers.
- **Tests (all passing): 72 across `tests/test_imf_components.py` (existing), `test_savg_pertoken_layers.py` (10), `test_savg_pertoken_gamma.py` (16), `test_probe_harness.py` (26 incl. erase) — run after the edits.** Highlights: with the head set to constant logits the per-token layers equal the constant-γ layers (both layer types); default layers carry no `gamma_head`; per-token forward equals a manual reference composition; gradients reach `gamma_head`; per-head decays change outputs; streaming `step()` equals the full scan for both layers in per-token mode and in default mode.
- Not done: no per-token variant of the multi-head Triton step (its `step()` was always a PyTorch loop and stays one); `MultiHeadSAVGLayer` per-token mode not benchmarked on a language task; no checkpoint-migration helper (not needed while the flag is off).

### 12.2 Erase experiment (probe-only, Python-loop scan; pair-token overwrite-MQAR, state ≈ 512, 2,000 steps, 3 seeds)
`savg_learn_erase` = SAVG with learned per-token decays plus a **delta-rule erase on the net memory M = S + A** (`M' (I − β k̂ k̂ᵀ) + g u vᵀ`, key side k̂ = v/|v|, β input-dependent), +65 parameters. Unit tests: β = 0 reproduces the learned-decay scan; β = 1 with decay 1 replaces the old value for the same key exactly; without erase the old value stays in superposition.

| Layer | Hard (12 writes / 6 keys): overall (overwritten / single) | Ret (12 writes / 12 keys): overall (overwritten / single) |
|---|---|---|
| SAVG learned γ (kernel) | 0.826 ± .004 (0.811 / 0.862) | 0.876 ± .007 (0.781 / 0.944) |
| **SAVG learned γ + erase** | **0.986 ± .003** (0.990 / 0.977) | **0.981 ± .005** (0.979 / 0.982) |
| GDN reference (erase) | 0.984 ± .008 (0.986 / 0.979) | 0.978 ± .008 (0.972 / 0.983) |

- SAVG with learned decay **and** erase matches the GDN reference on both settings, closing the 0.10–0.16 gap that remained after §9–§11; the learned-γ-only numbers also reproduce the earlier Python-loop run exactly, which independently confirms the kernel.
- Caveats: Python-loop implementation only (no kernel/backward for erase); synthetic overwrite tasks; not yet tested on the long-distance needle probe, with the tracking probes, or in a language model; erase couples S and A (the net memory is erased and re-split), so the repo's two-timescale S/A semantics are changed in this variant.

### 12.3 Open decisions
1. Whether to implement erase as a fused kernel (the transition `I − β k̂ k̂ᵀ` makes the adjoint more involved than the decay-only case; needs its own parity tests) or keep it probe-only until it is tested on longer-range and language tasks.
2. Whether to turn on `per_token_gamma` by default in training scripts (`scripts/training/train_imf_corpus.py` still uses the constant-γ default).
3. Re-run §8–§11 with the real layers inside a small language model before treating any of this as more than a synthetic result.

---

## 13. Fused Erase Kernel, Layer/Training Wiring & Real-Layer Probes (2026-12-07)

### 13.1 Fused Triton Delta-Rule Erase Kernel (`imf/savg_erase.py`)
- Implemented `pytorch_reference_savg_scan_erase`, `analytic_savg_backward_erase`, Triton `_er_fwd_kernel` & `_er_bwd_kernel`, `SAVGEraseFunction`, `savg_scan_erase`, and `savg_step_erase`.
- Matches the PyTorch reference and analytic backward across all 7 inputs (`dU`, `dV`, `dQ`, `dg`, `dgs`, `dga`, `dbeta`).
- Unit tests: `.venv/bin/python -m pytest tests/test_savg_erase.py -q` (`13 passed`).

### 13.2 Layer & Training-Script Wiring
- `triton_savg_kernel.py` (`FusedSAVGLayer`) and `multihead_savg.py` (`MultiHeadSAVGLayer`): Added opt-in `erase: bool = False` (requires `per_token_gamma=True`), `beta_head`, `savg_scan_erase`, and `savg_step_erase`.
- `scripts/training/train_imf_corpus.py`: Enabled `per_token_gamma=True` by default in `run_benchmark` and CLI (`--per_token_gamma` / `--no-per_token_gamma`), added `--erase` (default `False`), and saved both flags in checkpoints.
- `chat_imf.py`: Updated checkpoint loading to read `ckpt.get("per_token_gamma", False)` and `ckpt.get("erase", False)`.

### 13.3 Real-Layer Probes (`RealMH` wrapping `MultiHeadSAVGLayer`)
- **MQAR** (`benchmark_results/probe_round7_real_mqar_{hard,ret}.json`, 3 seeds, 2,000 steps, `state=2048` for `mh_*`, `484` for `gdn`):
  - Hard (12 writes / 6 keys): `mh_const` `0.622±0.012` (ow `0.471±0.011` / single `0.988±0.004`), `mh_pt` `0.855±0.005` (`0.834±0.008` / `0.904±0.002`), `mh_pt_erase` `0.982±0.004` (`0.981±0.004` / `0.986±0.004`), `gdn` `0.984±0.008` (`0.986±0.008` / `0.979±0.008`).
  - Ret (12 writes / 12 keys): `mh_const` `0.786±0.008` (`0.500±0.019` / `0.992±0.002`), `mh_pt` `0.903±0.003` (`0.811±0.010` / `0.970±0.003`), `mh_pt_erase` `0.975±0.005` (`0.958±0.011` / `0.987±0.002`), `gdn` `0.978±0.008` (`0.972±0.011` / `0.983±0.006`).
- **Long-distance Needle** (`benchmark_results/probe_round7_real_needle.json`, 3 seeds, 20,000 steps, `bs=32`, train `D` in `[4, 256]`):
  - `mh_const`: `dist32=0.055±0.005`, `dist128=0.053±0.005`, `dist256=0.068±0.016`, `dist512=0.066±0.009`.
  - `mh_pt`: `dist32=0.356±0.509`, `dist128=0.356±0.502`, `dist256=0.335±0.473`, `dist512=0.266±0.363`.
  - `mh_pt_erase`: `dist32=1.000±0.000`, `dist128=0.999±0.002`, `dist256=0.953±0.009`, `dist512=0.713±0.049`.

### 13.4 Small LM Check (`benchmarks/probes/lm_check.py`, `benchmark_results/lm_check.json`)
- Dataset: `data/real_text_sample.txt` (50 KB), 1,500 steps, 3 seeds, `d_model=128`, `num_heads=4`, `n_layers=3`:
  - `transformer` (864,768 params): `train_loss_last=1.5090±0.1171`, `val128=2.0939±0.0985`, `ppl128=8.12` (8s)
  - `const` (655,664 params): `train_loss_last=2.0726±0.0716`, `val128=2.3139±0.0288`, `val512=2.4225±0.0071`, `ppl128=10.11` (11s)
  - `per_token` (658,760 params): `train_loss_last=0.5108±0.0655`, `val128=3.6409±0.3207`, `val512=3.6474±0.3354`, `ppl128=38.13` (13s)
  - `per_token+erase` (660,308 params): `train_loss_last=0.3163±0.0432`, `val128=4.3107±0.1843`, `val512=4.3979±0.1842`, `ppl128=74.49` (14s)
- **Caveat**: On this 50 KB sample, `per_token` and `per_token+erase` overfit heavily (low train loss `0.51` / `0.32`, high validation loss `3.64` / `4.31`) compared to `const` (`val128=2.31`) and `transformer` (`val128=2.09`). A larger-corpus check (e.g. `data/frontier_corpus/frontier_technical_corpus.txt`, 42.5 MB) is needed to evaluate generalization at scale.
- **Frontier Corpus Check (`data/frontier_corpus/frontier_technical_corpus.txt`, 42.5 MB, `benchmark_results/lm_check_frontier.json`, 1,500 steps, 3 seeds)**:
  - `transformer` (911,872 params): `train_loss_last=1.9992±0.1139`, `val128=2.6792±0.0353`, `ppl128=14.57` (7s)
  - `const` (702,768 params): `train_loss_last=2.5325±0.1409`, `val128=2.9378±0.0173`, `val512=3.1260±0.1033`, `ppl128=18.87` (11s)
  - `per_token` (705,864 params): `train_loss_last=1.6508±0.0481`, `val128=2.4410±0.0363`, `val512=2.4048±0.0350`, `ppl128=11.48` (12s)
  - `per_token+erase` (707,412 params): `train_loss_last=1.5701±0.0497`, `val128=2.4373±0.0330`, `val512=2.4067±0.0314`, `ppl128=11.44` (13s)
  - On the 42.5 MB corpus, `per_token` and `per_token+erase` generalize cleanly, outperforming both `const` (`ppl128` `11.48`/`11.44` vs `18.87`) and `transformer` (`14.57`), and improving from `val128` to `val512` (`2.44` -> `2.40`) while `const` degrades (`2.94` -> `3.13`).

---

## 14. Scaled Frontier Run, INT8 State Quantization & Holographic Matrix State (2026-12-07)

### 14.1 Scaled Frontier Corpus (`d_model=256, n_layers=6`, 2,000 steps)
- `d_head=32` (`num_heads=8`) vs `d_head=64` (`num_heads=4`) in `savg_scan_erase`: `1.324 ms` vs `8.490 ms` ($6.4\times$ faster per layer).
- **Standard Causal Transformer (SDPA)** (`5,372,672` params): `Val Loss 2.6319`, `Val PPL 13.90` (`12.27 ms/step`).
- **IMF Multi-Head SAVG `+per-token-gamma +erase`** (`5,291,760` params, `num_heads=8`): `Val Loss 2.2825`, `Val PPL 9.80` (`21.54 ms/step`).

### 14.2 INT8 Recurrent State Quantization
- Added opt-in `int8_state: bool = False` to `MultiHeadSAVGLayer.step()`, `FusedSAVGLayer.step()`, `IMFMultiHeadLM.generate_step()`, and `chat_imf.py --int8_state` (`CosineSim = 0.999830` vs FP32 over 64 steps).

### 14.3 `feat/holographic-llm` Follow-up
- Ported `imf/spectral_diagnostics.py` (`16 passed`).
- Added opt-in `shift_keys` and $D \times D$ `matrix_state` to `HolographicHRRState` / `HolographicSequenceBlock` (`26 passed`), improving 6-pair associative-recall accuracy from `0.109±0.022` to `0.194±0.013`.

### 14.4 `bfloat16`, `torch.compile`, `--grad_ckpt` & `main` Sync
- Added `bfloat16` autocast-safe casting to `savg_scan_erase` and `savg_scan_pertoken`, `--bf16`, `--grad_ckpt`, `--seed`, and `--save_json` to `scripts/training/train_imf_corpus.py`, and `--compile` to `chat_imf.py`.
- `MultiHeadSAVGLayer.step()` (`d_model=256, num_heads=8`) under `torch.inference_mode()`: eager `0.582 ms` (`1717.6 tok/s`) $\to$ `torch.compile(mode="default")` `0.194 ms` (`5163.5 tok/s`, $3.0\times$ faster).
- Full SAVG + probe test suite: **113 passed** on both `feat/symplectic-clutch` (`1734d5d`) and `main` (`81f6df0`).
