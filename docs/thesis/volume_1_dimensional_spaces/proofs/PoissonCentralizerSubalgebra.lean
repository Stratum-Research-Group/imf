import Mathlib
import PoissonBracketJacobi

open Matrix

/-!
# Centralizer Subalgebra Closure Under the `J`-Twisted Matrix Bracket

For `poisson_bracket J A B = A * J * B - B * J * A` on `Matrix (Fin n) (Fin n) ℝ`:
1. `poisson_self_commute`: `poisson_bracket J H H = 0`.
2. `poisson_commute_symm`: `poisson_bracket J H G = 0 → poisson_bracket J G H = 0`.
3. `poisson_centralizer_closed`: elements commuting with `H` under `poisson_bracket J`
   are closed under `poisson_bracket J`.
-/

theorem poisson_self_commute {n : ℕ} (J H : Matrix (Fin n) (Fin n) ℝ) :
    poisson_bracket J H H = 0 := by
  unfold poisson_bracket
  simp only [sub_self]

theorem poisson_commute_symm {n : ℕ} (J H G : Matrix (Fin n) (Fin n) ℝ)
    (h_comm : poisson_bracket J H G = 0) :
    poisson_bracket J G H = 0 := by
  rw [poisson_bracket_anticomm, h_comm, neg_zero]

theorem poisson_centralizer_closed {n : ℕ} (J H G₁ G₂ : Matrix (Fin n) (Fin n) ℝ)
    (h_comm1 : poisson_bracket J H G₁ = 0)
    (h_comm2 : poisson_bracket J H G₂ = 0) :
    poisson_bracket J H (poisson_bracket J G₁ G₂) = 0 := by
  have h_jac := poisson_bracket_jacobi J H G₁ G₂
  have h_g2_h : poisson_bracket J G₂ H = 0 := by
    rw [poisson_bracket_anticomm J G₂ H, h_comm2, neg_zero]
  have h_term1 : poisson_bracket J (poisson_bracket J H G₁) G₂ = 0 := by
    rw [h_comm1]
    unfold poisson_bracket
    simp only [zero_mul, mul_zero, sub_self]
  have h_term3 : poisson_bracket J (poisson_bracket J G₂ H) G₁ = 0 := by
    rw [h_g2_h]
    unfold poisson_bracket
    simp only [zero_mul, mul_zero, sub_self]
  rw [h_term1, h_term3, zero_add, add_zero] at h_jac
  rw [poisson_bracket_anticomm J (poisson_bracket J G₁ G₂) H] at h_jac
  exact neg_eq_zero.mp h_jac

#print axioms poisson_self_commute
#print axioms poisson_commute_symm
#print axioms poisson_centralizer_closed
