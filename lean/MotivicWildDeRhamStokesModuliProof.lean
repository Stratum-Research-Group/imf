-- imf:keep-core (compiling Init-only model; exempt from NOTES normalizer)
-- Wild de Rham moduli & Stokes-irregularity dimension conservation (Nat arithmetic model).
-- Author: Nicholas Charles Mynhardt (Stratum Research Group)
-- Scope: STRUCTURAL MODEL.
import Init

namespace IMF.WildDeRhamStokesModuli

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

end IMF.WildDeRhamStokesModuli
