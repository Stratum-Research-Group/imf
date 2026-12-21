import Mathlib

/-!
# Transitive Equality and Zero-Upper-Bound Forcing on Natural Numbers
-/

theorem eq_trans_symm_left (gen tan rk : ℕ) (h1 : gen = tan) (h2 : gen = rk) :
    tan = rk :=
  h1.symm.trans h2

theorem eq_zero_of_le_zero_nat (rel obs : ℕ) (hle : rel ≤ obs) (h0 : obs = 0) :
    rel = 0 := by
  omega

theorem nat_sub_eq_zero_of_eq (a b : ℕ) (h : a = b) :
    a - b = 0 := by
  rw [h, Nat.sub_self]

#print axioms eq_trans_symm_left
#print axioms eq_zero_of_le_zero_nat
#print axioms nat_sub_eq_zero_of_eq
