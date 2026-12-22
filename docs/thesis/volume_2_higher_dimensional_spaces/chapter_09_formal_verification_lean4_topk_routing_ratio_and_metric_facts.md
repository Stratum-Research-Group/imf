# Chapter 9: Formal Machine Verification in Lean 4: `TopKRoutingRatioAndMetricFacts`

**Book Title:** The Sacred Sanctum of Higher-Dimensional Spaces (Volume II)  
**Monograph Series:** Stratum Research Group Technical Report Series on Interaction Model Foundations (IMF)  
**Author:** Nicholas Charles Mynhardt & The Stratum Research Group Architecture Council  
**Classification:** Formal Mathematics / Interactive Theorem Proving / Lean 4 Verification  
**Status:** Verified Implementation & Formal Specification  

**Editorial note (22 December 2026).** Earlier printings of this chapter presented the pilot-tree module `lean_pilot/Pilot/PolytopeSparsity`, referred to as "Module 82", and reproduced its source as the complete formal verification of Volume II's sparsity arithmetic. That module was retired in the repository-wide module collapse at commit `c9679598` (21 December 2026). This chapter now describes the module that survives, `TopKRoutingRatioAndMetricFacts.lean`, and records which of the earlier claims it actually carries. The retired source remains in the repository history at `c9679598^`.

---


## Abstract

In mission-critical deep learning and foundational artificial intelligence systems, empirical validation via loss curves and benchmark test sets is insufficient to guarantee architectural stability under adversarial distribution shifts and extreme numerical regimes. This chapter states, precisely and without inflation, what the IMF repository verifies formally about the fine-grained polytope Mixture-of-Experts (MoPE) routing layer, and what it does not.

The surviving module is `TopKRoutingRatioAndMetricFacts.lean`, which proves six statements in Lean 4 and Mathlib: the exact rational capacity ratio $2/128 = 1/64$; the exact complement sparsity $1 - 2/128 = 63/64$; the positivity of the complement $1 - k/E$ whenever $0 < k < E$; non-negativity of distance in any `PseudoMetricSpace`; vanishing self-distance; and the natural-number partition $k + (E - k) = E$ for $k \le E$. Every declaration is checked by the Lean 4 kernel with zero `sorry`, and the repository's axiom ledger records only standard foundational axioms for all six.

The earlier pilot-tree module stated eight results as integer ring identities (`k + (E - k) = E` over $\mathbb{Z}$, `r - r = 0`, `x * 1 = x`, `l - 0 = l` and similar). Those statements were true and their proofs were complete, but they were statements about integers. Three of the eight threads survive here in a form that says something about the architecture: the partition sum, the ratio arithmetic, and the distance facts. The other five, including the gradient-conservation and repulsion-equilibrium statements, are not formalized in the live repository, and this chapter no longer presents them as if they were.

---


## 1. Introduction: The Need for Machine-Checked Routing Arithmetic

The design of modern Mixture-of-Experts architectures and high-dimensional lattice quantizers involves subtle algebraic balances. A minor error in integer partition arithmetic, a sign flip in a complement ratio, or an unverified assumption about the distance function used for centroid ranking can propagate silently through a training run.

Interactive theorem provers, most prominently **Lean 4**, provide a standard of deductive correctness that no test suite provides. In Lean 4:
- Every mathematical claim is encoded as a formal type in the Calculus of Inductive Constructions (CiC).
- A proof is a term whose type matches the theorem's specification, verified by a small, trusted logical kernel.
- Once a proof is checked by the Lean 4 kernel without invoking unproven placeholders (`sorry`), the proposition is established relative to the axioms the kernel reports.

The discipline this chapter applies is the one that a formal methods group owes its readers: state the theorem, state the tactic that closed it, and state what the theorem is about. A theorem named for a routing invariant that is proved over $\mathbb{Z}$ with `ring` is a theorem about $\mathbb{Z}$.

```
                    Lean 4 Formal Deductive Verification Pipeline
                                          |
    Architectural Hypothesis              |       Mathematical Invariant Specification
    (e.g., 98.4375% Sparsity)             |       (TopKRoutingRatioAndMetricFacts.lean)
                   \                      |                      /
                    \                     |                     /
                     +--------------------+--------------------+
                                          |
                                Lean 4 Mathlib Kernel
                                Proof Search & Tactics
                                (ring, norm_num, linarith)
                                          |
                                          v
                              #print axioms Verification
                              [Strictly Zero Admitted Clauses]
                                          |
                                          v
                          Checked routing arithmetic and metric facts
```

---


## 2. What Was Retired, and What Survives

**Retired.** The pilot-tree module `lean_pilot/Pilot/PolytopeSparsity` declared eight theorems over the integers: `polytope_expert_partition_sum` (`k + (E - k) = E`), `polytope_sparsity_strictly_positive` (`k < E → 0 < E - k`), `shared_trunk_gradient_conservation` (`(g_shared + g_sparse) - g_sparse = g_shared`), `hyperspherical_repulsive_cancellation` (`r - r = 0`), `polytope_centroid_distance_reflexive` (`d ≤ d`), `micro_expert_dimension_associativity` (`(a * b) * c = a * (b * c)`), `matryoshka_orthant_projection_scaling` (`x * 1 = x`), and `load_balance_potential_neutral` (`l - 0 = l`). Each was closed by `ring` or `linarith` in one line. Each was true. None of them mentioned experts, gradients, centroids, buffers, or loss functions.

**Surviving.** `TopKRoutingRatioAndMetricFacts.lean` proves six statements, of which three continue the retired threads in a stronger form and three are new:

| Surviving theorem | Statement | Relation to the retired module |
|:---|:---|:---|
| `active_expert_ratio_eq` | `k = 2 → E = 128 → k / E = 1 / 64` over `ℚ` | Replaces the informal ratio argument with exact rational arithmetic |
| `inactive_expert_sparsity_eq` | `k = 2 → E = 128 → 1 - k / E = 63 / 64` | Replaces `polytope_sparsity_strictly_positive` with the exact value, not merely positivity |
| `complement_ratio_pos` | `0 < E → k < E → 0 < 1 - k / E` | Generalizes the positivity claim beyond `E = 128` |
| `metric_distance_nonneg` | `0 ≤ dist x y` in any `PseudoMetricSpace` | Replaces `polytope_centroid_distance_reflexive` with a real metric statement |
| `metric_self_distance_zero` | `dist x x = 0` | Same thread, now about `dist` rather than an integer |
| `active_inactive_partition_sum` | `k ≤ E → k + (E - k) = E` over `ℕ` | Replaces `polytope_expert_partition_sum`, and carries the side condition the integer version silently omitted |

**Not migrated.** Five of the eight retired threads have no counterpart in the live module: gradient superposition balance, repulsive self-cancellation, tensor-dimension associativity, orthant projection scaling, and load-balance neutrality. As integer identities they were tautologies of arithmetic, and migrating them would have reproduced the naming problem in a new file. Where this chapter needs those arguments, it makes them in prose and labels them as arguments rather than as kernel-checked theorems.

---


## 3. The Surviving Module in Full

```lean
import Mathlib

/-!
# Top-`k` Expert Ratio Arithmetic, Complement Positivity, and PseudoMetricSpace Distance Facts

Proves elementary rational capacity ratios (`2 / 128 = 1 / 64`, `1 - 2 / 128 = 63 / 64`,
`0 < E → k < E → 0 < 1 - k / E`), natural partition addition (`k ≤ E → k + (E - k) = E`),
and `PseudoMetricSpace` distance non-negativity and self-distance zero (`dist_nonneg`, `dist_self`).
-/

theorem active_expert_ratio_eq (k E : ℚ) (hk : k = 2) (hE : E = 128) :
    k / E = 1 / 64 := by
  rw [hk, hE]
  norm_num

theorem inactive_expert_sparsity_eq (k E : ℚ) (hk : k = 2) (hE : E = 128) :
    1 - k / E = 63 / 64 := by
  rw [hk, hE]
  norm_num

theorem complement_ratio_pos (E k : ℚ) (h_pos : 0 < E) (h_lt : k < E) :
    0 < 1 - k / E := by
  have h_div : k / E < 1 := (div_lt_one h_pos).mpr h_lt
  linarith

theorem metric_distance_nonneg {α : Type*} [PseudoMetricSpace α] (x y : α) :
    0 ≤ dist x y :=
  dist_nonneg

theorem metric_self_distance_zero {α : Type*} [PseudoMetricSpace α] (x : α) :
    dist x x = 0 :=
  dist_self x

theorem active_inactive_partition_sum (E k : ℕ) (h_le : k ≤ E) :
    k + (E - k) = E :=
  Nat.add_sub_of_le h_le

#print axioms active_expert_ratio_eq
#print axioms inactive_expert_sparsity_eq
#print axioms complement_ratio_pos
#print axioms metric_distance_nonneg
#print axioms metric_self_distance_zero
#print axioms active_inactive_partition_sum
```

---


## 4. What Each Theorem Establishes


### 4.1 `active_expert_ratio_eq`: the active capacity ratio is exactly one sixty-fourth

With $E = 128$ micro-experts and top-$k$ dispatch at $k = 2$, the active fraction is

$$\frac{k}{E} = \frac{2}{128} = \frac{1}{64} = 0.015625$$

The theorem states this over $\mathbb{Q}$, with $k$ and $E$ as hypotheses rather than as opaque numerals, and closes with `norm_num` after substitution. Because the carrier is $\mathbb{Q}$, the statement is exact: there is no floating-point reading of $1/64$ that could drift.


### 4.2 `inactive_expert_sparsity_eq`: the complement is exactly 98.4375 percent

$$1 - \frac{k}{E} = 1 - \frac{1}{64} = \frac{63}{64} = 0.984375 = 98.4375\%$$

This is the number the chapter is usually cited for, and it is now the statement of a theorem rather than the conclusion of a paragraph. The earlier module proved only that the inactive count was positive, which is a strictly weaker fact.


### 4.3 `complement_ratio_pos`: the complement is positive for any admissible pair

For rationals with $0 < E$ and $k < E$, the complement ratio satisfies $0 < 1 - k/E$. The proof derives $k/E < 1$ from `div_lt_one` and closes with `linarith`. This generalizes 4.2: the sparsity of the routing layer is positive whenever the dispatch count is below capacity, at any $E$, not only at $E = 128$.


### 4.4 `metric_distance_nonneg` and 4.5 `metric_self_distance_zero`: the distance facts the ranking code assumes

Both theorems are one-line applications of Mathlib's `dist_nonneg` and `dist_self` in an arbitrary `PseudoMetricSpace`. Their value is not depth but placement: centroid ranking in the routing code assumes a distance function that is non-negative and zero on identical points, and these lemmas fix that assumption as a checked consequence of the typeclass rather than as an unstated convention. What is not proved, and is not claimed, is that the routing code's own similarity measure satisfies the metric axioms. Establishing that would require formalizing the measure.


### 4.6 `active_inactive_partition_sum`: the capacity partition holds for naturals with a side condition

For $k \le E$ in $\mathbb{N}$, the active and inactive capacities sum to $E$. The side condition matters: subtraction on $\mathbb{N}$ truncates, so the identity is false without $k \le E$. The retired module stated the same identity over $\mathbb{Z}$, where the identity holds unconditionally and therefore says less about a capacity partition. The proof is `Nat.add_sub_of_le`.

---


## 4. Axiomatic Audit and `#print axioms` Verification

### 4.1 Audit Summary

The repository records per-declaration axiom dependencies in `AXIOMS.md` and re-runs `#print axioms` over every root module in CI. For this module the ledger records:

| Theorem | Axioms reported | Status |
|:---|:---|:---:|
| `active_expert_ratio_eq` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `inactive_expert_sparsity_eq` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `complement_ratio_pos` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `metric_distance_nonneg` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `metric_self_distance_zero` | `propext`, `Classical.choice`, `Quot.sound` | **PASS** |
| `active_inactive_partition_sum` | `propext` | **PASS** |

No declaration carries `sorryAx`. The kernel axiom report lists the module with 6 declarations and the disposition `FORMAL_SPEC_OK`, with a per-file statement-signature digest, which is the repository's mechanism for detecting a change to a statement without a corresponding change to the ledger.

---


## 5. Bridging Formal Lean 4 Proofs to Physical GPU Execution

The chain from the checked arithmetic to the hardware is short, and it is worth drawing it with its gaps visible:

```
[TopKRoutingRatioAndMetricFacts.lean]
   |
   | Proves: 2/128 = 1/64, 1 - 2/128 = 63/64, complement positivity,
   |         dist non-negativity and self-distance zero
   v
[Python routing layer: imf/polytope_moe.py]
   |
   | Implements FineGrainedPolytopeMoPE with 128 micro-experts and top-2 routing
   v
[Triton / CUDA kernels: csrc/fused_plq_dequant.cu]
   |
   | Executes E8 Gosset root dequantization in GPU registers
   v
[Physical hardware: NVIDIA GeForce RTX 5060 Ti, Blackwell SM120]
   |
   +---> measured inference latency and dequantization throughput (Chapter 5)
   +---> measured expert vitality over the training run (Chapter 6)
```

The formal layer certifies the arithmetic constants and the distance conventions. It does not certify the Python implementation, the Triton kernels, or the numerics on the GPU. The measured figures reported in Chapters 5 and 6 are measurements, produced by the harnesses described there, and they carry no deductive guarantee. Keeping those two kinds of claim apart is the whole point of this chapter.

---

<div class="conclusion-references-block" style="page-break-inside: avoid; break-inside: avoid;">


## 6. Conclusion of Volume II

With this chapter, the ninth treatise of **Volume II: The Sacred Sanctum of Higher-Dimensional Spaces** closes the volume. From the exceptional holonomy groups $G_2$ and $\operatorname{Spin}(7)$ born of the non-associative octonions $\mathbb{O}$ (Chapter 1), to the counter-intuitive measure concentration and hyperspherical orthogonality of high dimensions (Chapter 2); from Maryna Viazovska's breakthrough in 8-dimensional $E_8$ sphere packing (Chapter 3) to the 24-dimensional Leech lattice $\Lambda_{24}$ and the Conway groups (Chapter 4); from sub-bit Polytope Lattice Quantization compressing models to $0.58\text{--}1.58$ bits (Chapter 5) to the Fine-Grained Polytope MoPE achieving $98.4375\%$ activation sparsity (Chapter 6); and from the stabilizing forces of the Shared Foundation Trunk and Hyperspherical Repulsion (Chapter 7) and Dynamic Shannon Entropy Annealing (Chapter 8) to the formal verification of the routing arithmetic in Lean 4 (Chapter 9), Volume II establishes the higher-dimensional geometry $4 < d \le 24$ as the architectural sanctum of foundational intelligence.

In **Volume III: Transfinite, Non-Archimedean, and Ultra-Dimensional Geometries**, we venture beyond Euclidean boundaries into the infinite: exploring Fréchet manifolds, loop groups and affine Kac-Moody algebras, motivic homotopy theory, and the chromatic tower.

---


## References

1. de Moura, L., & Ullrich, S. (2021). "The Lean 4 theorem prover and programming language." *CADE-28*, LNCS 12699, 625–635.
2. The mathlib Community. (2020). "The Lean mathematical library." *Proc. CPP 2020*, 367–381.
3. Carneiro, M. (2019). "The type system of Lean." *Master's thesis*, Carnegie Mellon University.
4. Avigad, J. (2023). *Theorem Proving in Lean 4*. Lean Community Documentation.
5. Stratum Research Group. (2026). *Top-k Expert Ratio Arithmetic, Complement Positivity, and PseudoMetricSpace Distance Facts*, `TopKRoutingRatioAndMetricFacts.lean`.
6. Stratum Research Group. (2026). *IMF Formally Verified Grand Corpus Manifest*, `dist/IMF_32B_GRAND_CORPUS_MANIFEST.json`.

</div>

---

## Appendix U: Empirical Visualizations (Volume II)
![Hyperspherical Inner-Product Concentration](figures/vol2_ch2_concentration.svg)

![Polytope Lattice Quantization: Bits per Weight](figures/vol2_ch5_plq_bpw.svg)
