import Mathlib

/-!
# Genus-Two Torus Betti-Formula Evaluations (`2 * g`, `2 ^ (2 * g)`, Alternating Sum)
-/

def surface_genus : ℕ := 2

def double_genus (g : ℕ) : ℕ := 2 * g

def two_pow_double_genus (g : ℕ) : ℕ := 2 ^ (2 * g)

theorem double_genus_at_two :
    double_genus surface_genus = 4 :=
  rfl

theorem two_pow_double_genus_at_two :
    two_pow_double_genus surface_genus = 16 := by
  unfold two_pow_double_genus surface_genus
  decide

theorem alternating_binomial_four_sum_zero :
    (1 : ℤ) - 4 + 6 - 4 + 1 = 0 := by
  decide

theorem two_mul_one_add_at_one (h21 : ℕ) (h : h21 = 1) :
    2 * (1 + h21) = double_genus surface_genus := by
  rw [h]
  decide

#print axioms double_genus_at_two
#print axioms two_pow_double_genus_at_two
#print axioms alternating_binomial_four_sum_zero
#print axioms two_mul_one_add_at_one
