-- imf:keep-core (compiling Init-only model; exempt from NOTES normalizer)
-- Katz differential Galois group & local-to-global slope conservation (Nat arithmetic model).
-- Author: Nicholas Charles Mynhardt (Stratum Research Group)
-- Scope: STRUCTURAL MODEL.
import Init

namespace IMF.KatzGaloisDifferential

structure KatzExtensionData where
  local_slope_num : Nat
  local_slope_den : Nat
  galois_dim : Nat
  tame_dim : Nat
  h_den_pos : local_slope_den ≥ 1
  h_dim : galois_dim ≥ tame_dim

theorem katz_galois_dim_ge_tame (k : KatzExtensionData) :
    k.tame_dim ≤ k.galois_dim := by
  exact k.h_dim

theorem katz_den_pos (k : KatzExtensionData) :
    k.local_slope_den ≥ 1 := by
  exact k.h_den_pos

end IMF.KatzGaloisDifferential
