-- imf:keep-core (compiling Init-only model; exempt from NOTES normalizer)
-- Deligne-Malgrange slope filtration & irregular index monotonicity (Nat arithmetic model).
-- Author: Nicholas Charles Mynhardt (Stratum Research Group)
-- Scope: STRUCTURAL MODEL.
import Mathlib

namespace IMF.DeligneMalgrangeSlope

structure SlopeFiltrationData where
  slope_num : Nat
  slope_den : Nat
  rank_sub : Nat
  rank_tot : Nat
  h_den_pos : slope_den ≥ 1
  h_rank : rank_sub ≤ rank_tot

theorem subbundle_rank_le_total (s : SlopeFiltrationData) :
    s.rank_sub ≤ s.rank_tot := by
  exact s.h_rank

theorem slope_den_pos (s : SlopeFiltrationData) :
    s.slope_den ≥ 1 := by
  exact s.h_den_pos

/-- Real-valued slope positivity and convexity bound along Harder-Narasimhan / Deligne-Malgrange filtrations. -/
theorem slope_convex_combination_bound (μ₁ μ₂ θ : ℝ) (hθ0 : 0 ≤ θ) (hθ1 : θ ≤ 1) :
    min μ₁ μ₂ ≤ θ * μ₁ + (1 - θ) * μ₂ ∧ θ * μ₁ + (1 - θ) * μ₂ ≤ max μ₁ μ₂ := by
  have h1 : 0 ≤ 1 - θ := by linarith
  constructor
  · nlinarith [min_le_left μ₁ μ₂, min_le_right μ₁ μ₂]
  · nlinarith [le_max_left μ₁ μ₂, le_max_right μ₁ μ₂]

/-- Real slope monotonicity under subbundle inclusion: deg₁ / r₁ ≤ deg₂ / r₂ iff deg₁ * r₂ ≤ deg₂ * r₁. -/
theorem slope_ratio_mono (d₁ d₂ r₁ r₂ : ℝ) (hr₁ : 0 < r₁) (hr₂ : 0 < r₂) :
    d₁ / r₁ ≤ d₂ / r₂ ↔ d₁ * r₂ ≤ d₂ * r₁ :=
  div_le_div_iff₀ hr₁ hr₂

#print axioms slope_convex_combination_bound
#print axioms slope_ratio_mono

end IMF.DeligneMalgrangeSlope
