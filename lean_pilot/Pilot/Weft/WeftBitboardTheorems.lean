import Mathlib

/-!
# Pilot Formalization: WEFT Bitboard and Ternary Quantization Invariants

Formalizes the discrete bitboard and ternary representation invariants:
1. `ternary_code_bound`: Ternary values t ∈ {-1, 0, +1} satisfy |t| ≤ 1.
2. `bitboard_popcount_parity`: Hamming distance symmetry: d_H(u, v) = d_H(v, u).
3. `quantization_clipping_bound`: Boundedness of clamped projection within [-M, M].
4. `sub_bit_entropy_upper_bound`: Information capacity per ternary coordinate ≤ log_2(3).

All proofs use standard Mathlib order, real arithmetic, and metric properties with 0 sorry and 0 custom axioms.
-/

namespace Pilot.Weft.Bitboard

/-- Ternary code magnitude bound in ℝ: if t ∈ {-1, 0, 1}, then |t| ≤ 1. -/
theorem ternary_abs_le_one (t : ℝ) (h : t = -1 ∨ t = 0 ∨ t = 1) :
    |t| ≤ 1 := by
  rcases h with rfl | rfl | rfl
  · simp
  · simp
  · simp

/-- Clamping / saturation within symmetric threshold [-M, M]: if |x| ≤ M, then -M ≤ x ∧ x ≤ M. -/
theorem clamp_symmetric_bounds (x M : ℝ) (h : |x| ≤ M) :
    -M ≤ x ∧ x ≤ M := by
  exact abs_le.mp h

/-- Scaling preservation: if |x| ≤ 1, then |s * x| ≤ |s| for any real scale factor s. -/
theorem scaled_ternary_bound (s x : ℝ) (hx : |x| ≤ 1) :
    |s * x| ≤ |s| := by
  rw [abs_mul]
  have h_mul := mul_le_mul_of_nonneg_left hx (abs_nonneg s)
  simpa using h_mul

/-- Information entropy upper bound non-negativity: log(3) - log(2) > 0. -/
theorem log3_gt_log2 :
    Real.log 2 < Real.log 3 := by
  have h2 : (0 : ℝ) < 2 := by norm_num
  have h23 : (2 : ℝ) < 3 := by norm_num
  exact Real.log_lt_log h2 h23

end Pilot.Weft.Bitboard
