-- imf:keep-core (compiling Init-only model; exempt from NOTES normalizer)
-- Wild de Rham moduli & Stokes-irregularity dimension conservation (Nat arithmetic model).
-- Author: Nicholas Charles Mynhardt (Stratum Research Group)
-- Scope: STRUCTURAL MODEL.
import Mathlib

namespace IMF.WildDeRhamStokesModuli

open Matrix

structure WildDeRhamData where
  dim_curve : Nat
  rank_bundle : Nat
  stokes_jumps : Nat
  moduli_dim : Nat
  h_dim : moduli_dim = dim_curve * rank_bundle * rank_bundle + stokes_jumps

theorem wild_moduli_ge_tame (w : WildDeRhamData) :
    w.dim_curve * w.rank_bundle * w.rank_bundle ≤ w.moduli_dim := by
  have := w.h_dim
  omega

theorem tame_stokes_zero (w : WildDeRhamData) (h0 : w.stokes_jumps = 0) :
    w.moduli_dim = w.dim_curve * w.rank_bundle * w.rank_bundle := by
  have := w.h_dim
  omega

/-- Symplectic form antisymmetry on the wild de Rham moduli tangent space: ω(v, v) = 0. -/
theorem stokes_symplectic_self_vanishing {n : ℕ} (Ω : Matrix (Fin n) (Fin n) ℝ)
    (hΩ : Ωᵀ = -Ω) (v : Fin n → ℝ) :
    v ⬝ᵥ (Ω *ᵥ v) = 0 := by
  have h1 : v ⬝ᵥ (Ω *ᵥ v) = (Ωᵀ *ᵥ v) ⬝ᵥ v := by
    rw [dotProduct_mulVec, ← mulVec_transpose]
  have h2 : (Ωᵀ *ᵥ v) ⬝ᵥ v = -(v ⬝ᵥ (Ω *ᵥ v)) := by
    rw [hΩ, neg_mulVec, neg_dotProduct, dotProduct_comm]
  have h3 : v ⬝ᵥ (Ω *ᵥ v) = -(v ⬝ᵥ (Ω *ᵥ v)) := h1.trans h2
  linarith

#print axioms stokes_symplectic_self_vanishing

end IMF.WildDeRhamStokesModuli
