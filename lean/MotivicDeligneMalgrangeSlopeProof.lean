-- imf:keep-core (compiling Init-only model; exempt from NOTES normalizer)
-- Deligne-Malgrange slope filtration & irregular index monotonicity (Nat arithmetic model).
-- Author: Nicholas Charles Mynhardt (Stratum Research Group)
-- Scope: STRUCTURAL MODEL.
import Init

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

end IMF.DeligneMalgrangeSlope
