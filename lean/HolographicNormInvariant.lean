import Mathlib
import Pilot.CayleyNormPreservation

open Matrix

namespace IMF.HolographicFormal

/-!
# Holographic HRR + Cayley SO(D) Invariants
1. Exact unitary-spectrum HRR frequency-domain bind/unbind round-trip identity.
2. Energy conservation and quadratic Lyapunov step bound for damped Cayley-HRR updates.
-/

theorem hrr_unitary_frequency_round_trip (z w : ℂ) (hz : ‖z‖ = 1) :
    star z * (z * w) = w := by
  have hzz : star z * z = 1 := by
    rw [Complex.star_def, mul_comm, Complex.mul_conj, Complex.normSq_eq_norm_sq, hz]
    norm_num
  calc
    star z * (z * w) = (star z * z) * w := by ring
    _ = 1 * w := by rw [hzz]
    _ = w := one_mul w

theorem hrr_unitary_frequency_norm_preservation (z w : ℂ) (hz : ‖z‖ = 1) :
    ‖z * w‖ = ‖w‖ := by
  rw [norm_mul, hz, one_mul]

theorem dotProduct_add_le_two_mul {n : ℕ} (x y : Fin n → ℝ) :
    (x + y) ⬝ᵥ (x + y) ≤ 2 * (x ⬝ᵥ x) + 2 * (y ⬝ᵥ y) := by
  have hnonneg : 0 ≤ (x - y) ⬝ᵥ (x - y) := by
    apply Finset.sum_nonneg
    intro i _
    exact mul_self_nonneg (x i - y i)
  have hid : (x + y) ⬝ᵥ (x + y) + (x - y) ⬝ᵥ (x - y) =
      2 * (x ⬝ᵥ x) + 2 * (y ⬝ᵥ y) := by
    simp only [dotProduct, Pi.add_apply, Pi.sub_apply]
    have hsum : ∑ i : Fin n, ((x i + y i) * (x i + y i) + (x i - y i) * (x i - y i)) =
        ∑ i : Fin n, (2 * (x i * x i) + 2 * (y i * y i)) := by
      refine Finset.sum_congr rfl ?_
      intro i _
      ring
    rw [← Finset.sum_add_distrib, hsum, Finset.sum_add_distrib, ← Finset.mul_sum, ← Finset.mul_sum]
  linarith

theorem holographic_damped_cayley_step_bound {n : ℕ}
    (A : Matrix (Fin n) (Fin n) ℝ) (hA : Aᵀ = -A)
    (γ : ℝ) (s b : Fin n → ℝ) :
    let U : Matrix (Fin n) (Fin n) ℝ := (1 + A)⁻¹ * (1 - A)
    let next : Fin n → ℝ := (γ • (U *ᵥ s)) + b
    next ⬝ᵥ next ≤ 2 * (γ * γ) * (s ⬝ᵥ s) + 2 * (b ⬝ᵥ b) := by
  intro U next
  have hquad := dotProduct_add_le_two_mul (γ • (U *ᵥ s)) b
  have hscale : (γ • (U *ᵥ s)) ⬝ᵥ (γ • (U *ᵥ s)) =
      (γ * γ) * ((U *ᵥ s) ⬝ᵥ (U *ᵥ s)) := by
    simp only [dotProduct, Pi.smul_apply, smul_eq_mul]
    rw [Finset.mul_sum]
    refine Finset.sum_congr rfl ?_
    intro i _
    ring
  have hnorm : (U *ᵥ s) ⬝ᵥ (U *ᵥ s) = s ⬝ᵥ s :=
    IMF.CayleyFormal.cayley_norm_preservation A hA s
  rw [hscale, hnorm] at hquad
  linarith

#print axioms hrr_unitary_frequency_round_trip
#print axioms hrr_unitary_frequency_norm_preservation
#print axioms holographic_damped_cayley_step_bound

end IMF.HolographicFormal
