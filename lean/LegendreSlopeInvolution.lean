import Mathlib

namespace IMF.LegendreSlopeInvolution

/-!
# Legendre Dual-Slope Involution `s ↦ s / (s - 1)` on `(1, ∞)`
-/

/-- For `s > 1`, the conjugate slope `s' = s / (s - 1)` satisfies `1 < s'` and `s' / (s' - 1) = s`. -/
theorem legendre_slope_involution (s : ℝ) (hs : 1 < s) :
    let s' := s / (s - 1)
    1 < s' ∧ s' / (s' - 1) = s := by
  have hs1 : 0 < s - 1 := sub_pos.mpr hs
  have hs'_gt : 1 < s / (s - 1) := by
    rw [one_lt_div hs1]
    linarith
  refine ⟨hs'_gt, ?_⟩
  have hne : s - 1 ≠ 0 := ne_of_gt hs1
  field_simp [hne]
  ring

#print axioms legendre_slope_involution

end IMF.LegendreSlopeInvolution
