import Mathlib

/-!
# Exponential Moving Average Convex Bound and Natural Order Inequalities
-/

namespace IMF.EmaConvexityBound

/-- Real-valued EMA convex bound: if `|m| ≤ B`, `|g| ≤ B`, and `β ∈ [0, 1]`,
    then `|β * m + (1 - β) * g| ≤ B`. -/
theorem ema_real_convex_bound (β m g B : ℝ) (hβ0 : 0 ≤ β) (hβ1 : β ≤ 1)
    (hm : |m| ≤ B) (hg : |g| ≤ B) :
    |β * m + (1 - β) * g| ≤ B := by
  have h1 : 0 ≤ 1 - β := by linarith
  calc
    |β * m + (1 - β) * g| ≤ |β * m| + |(1 - β) * g| := abs_add_le _ _
    _ = |β| * |m| + |1 - β| * |g| := by rw [abs_mul, abs_mul]
    _ = β * |m| + (1 - β) * |g| := by rw [abs_of_nonneg hβ0, abs_of_nonneg h1]
    _ ≤ β * B + (1 - β) * B := by nlinarith
    _ = B := by ring

/-- If `m ≤ 255`, then `min m g ≤ 255`. -/
theorem nat_min_le_255 (m g : Nat) (h_m : m ≤ 255) (_h_g : g ≤ 255) :
    min m g ≤ 255 := Nat.le_trans (Nat.min_le_left m g) h_m

/-- If `q ≤ 255`, then `q < 256`. -/
theorem nat_le_255_lt_256 (q : Nat) (h_q : q ≤ 255) :
    q < 256 := Nat.lt_succ_of_le h_q

/-- Right multiplication on `Nat` preserves `K ≤ L`. -/
theorem nat_mul_right_mono_bound (L K S : Nat) (h_k : K ≤ L) :
    K * S ≤ L * S := Nat.mul_le_mul_right S h_k

/-- Scaling on `Nat` preserves `q1 ≤ q2`. -/
theorem scale_order_preserved (q1 q2 s : Nat) (h_le : q1 ≤ q2) :
    q1 * s ≤ q2 * s := Nat.mul_le_mul_right s h_le

#print axioms ema_real_convex_bound
#print axioms nat_min_le_255
#print axioms nat_le_255_lt_256
#print axioms nat_mul_right_mono_bound
#print axioms scale_order_preserved

end IMF.EmaConvexityBound
