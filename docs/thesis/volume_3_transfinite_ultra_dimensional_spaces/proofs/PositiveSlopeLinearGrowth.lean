import Mathlib

/-!
# Strict Monotonicity of `λ * n` for `1 ≤ λ` and Reflexive Inequality From Equality
-/

theorem mul_succ_gt_mul_of_pos (lam n : ℕ) (hpos : 1 ≤ lam) :
    lam * n < lam * (n + 1) := by
  have h1 : lam * (n + 1) = lam * n + lam := by ring
  rw [h1]
  exact Nat.lt_add_of_pos_right hpos

theorem ge_of_eq_nat (a b : ℕ) (h : a = b) :
    b ≤ a := by
  rw [h]

#print axioms mul_succ_gt_mul_of_pos
#print axioms ge_of_eq_nat
