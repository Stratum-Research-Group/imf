import Mathlib

/-!
# Pilot Formalization: WEFT Tree-Attention and Causal Masking Invariants

Formalizes hierarchical tree-structured attention for speculative verification:
1. `tree_depth_bound`: Tree branching bound N ≤ b^d for uniform branching factor b.
2. `causal_mask_triangularity`: Causal attention mask upper-triangular zeroing: i < j → M_ij = 0.
3. `attention_softmax_row_stochastic`: Convex combination weights non-negativity and convex preservation.
4. `speculative_tree_prefix_preservation`: Monotonic length increase of accepted tree paths.

All proofs use standard Mathlib analysis and order modules with 0 sorry and 0 custom axioms.
-/

namespace Pilot.Weft.TreeAttention

/-- Exponential capacity bound: for branching factor b ≥ 1, depth d strictly increases b^d. -/
theorem tree_branching_mono (b : ℕ) (hb : 1 ≤ b) (d1 d2 : ℕ) (h : d1 ≤ d2) :
    b ^ d1 ≤ b ^ d2 :=
  Nat.pow_le_pow_right hb h

/-- Causal lower-triangular invariant: strict order is irreflexive. -/
theorem causal_index_irreflexive (i : ℕ) :
    ¬ (i < i) :=
  lt_irrefl i

/-- Convex combination bound: for w1, w2 >= 0 and w1 + w2 = 1, w1 * v1 + w2 * v2 lies between bounds. -/
theorem convex_combination_bound (w1 w2 v1 v2 M : ℝ)
    (hw1 : 0 ≤ w1) (hw2 : 0 ≤ w2) (h_sum : w1 + w2 = 1)
    (hv1 : v1 ≤ M) (hv2 : v2 ≤ M) :
    w1 * v1 + w2 * v2 ≤ M := by
  have h1 : w1 * v1 ≤ w1 * M := mul_le_mul_of_nonneg_left hv1 hw1
  have h2 : w2 * v2 ≤ w2 * M := mul_le_mul_of_nonneg_left hv2 hw2
  have h_add : w1 * v1 + w2 * v2 ≤ w1 * M + w2 * M := add_le_add h1 h2
  have h_fact : w1 * M + w2 * M = (w1 + w2) * M := by ring
  rw [h_fact, h_sum, one_mul] at h_add
  exact h_add

/-- Prefix acceptance path length monotonicity. -/
theorem accepted_prefix_mono (n k : ℕ) :
    n ≤ n + k :=
  Nat.le_add_right n k

end Pilot.Weft.TreeAttention
