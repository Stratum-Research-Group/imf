-- imf:keep-core (compiling Init-only model; exempt from NOTES normalizer)
-- Laumon local Fourier-Laplace transform & Deligne stationary phase bookkeeping.
-- Author: Nicholas Charles Mynhardt (Stratum Research Group)
-- Scope: STRUCTURAL MODEL. Hypotheses are packaged in structures; theorems are
-- arithmetic consequences, not proofs of stationary phase on D-modules.
import Mathlib

namespace IMF.FourierLaplaceDeligne

structure StationaryPhaseData where
  rank_M : Nat
  swan_zero : Nat
  swan_inf : Nat
  fourier_rank : Nat
  h_fourier_rank : fourier_rank = rank_M + swan_zero + swan_inf

theorem fourier_rank_ge_input_rank (s : StationaryPhaseData) :
    s.rank_M ≤ s.fourier_rank := by
  have := s.h_fourier_rank; omega

theorem unramified_fourier_rank_exact (s : StationaryPhaseData)
    (h0 : s.swan_zero = 0) (hinf : s.swan_inf = 0) :
    s.fourier_rank = s.rank_M := by
  have := s.h_fourier_rank; omega

structure LaumonLocalSlopeData where
  slope_num : Nat
  slope_den : Nat
  dual_num : Nat
  dual_den : Nat
  h_gt_one : slope_num > slope_den
  h_den_pos : slope_den ≥ 1
  h_legendre_num : dual_num = slope_num
  h_legendre_den : dual_den = slope_num - slope_den

theorem laumon_dual_slope_gt_one (l : LaumonLocalSlopeData) :
    l.dual_num > l.dual_den := by
  have := l.h_gt_one
  have := l.h_den_pos
  have := l.h_legendre_num
  have := l.h_legendre_den
  omega

/-- Legendre slope involution: for s > 1, the dual slope s' = s / (s - 1) satisfies s' > 1 and (s' / (s' - 1)) = s. -/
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

end IMF.FourierLaplaceDeligne
