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
