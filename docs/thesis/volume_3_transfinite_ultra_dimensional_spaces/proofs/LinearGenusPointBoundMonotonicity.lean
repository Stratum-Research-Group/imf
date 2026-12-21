import Mathlib

/-!
# Linear Formula `fp + 2 * g - 2` Lower Bound, Evenness of `2 * g`, and Strict Monotonicity
-/

def linear_genus_bound (fp g : ℕ) : ℕ :=
  fp + 2 * g - 2

theorem linear_genus_bound_ge_base (fp g : ℕ) (hg : 1 ≤ g) :
    fp ≤ linear_genus_bound fp g := by
  unfold linear_genus_bound
  omega

theorem sub_pos_of_lt_nat (r g : ℕ) (h : r < g) :
    0 < g - r := by
  omega

theorem double_nat_mod_two_zero (g : ℕ) :
    (2 * g) % 2 = 0 :=
  Nat.mul_mod_right 2 g

theorem linear_genus_bound_strict_mono (fp g1 g2 : ℕ) (hg1 : 1 ≤ g1) (h_lt : g1 < g2) :
    linear_genus_bound fp g1 < linear_genus_bound fp g2 := by
  unfold linear_genus_bound
  omega

#print axioms linear_genus_bound_ge_base
#print axioms sub_pos_of_lt_nat
#print axioms double_nat_mod_two_zero
#print axioms linear_genus_bound_strict_mono
