-- Wild ramification: Swan conductor / slope bookkeeping (Nat arithmetic model).
-- Author: Nicholas Charles Mynhardt (Stratum Research Group)
-- Scope: STRUCTURAL MODEL. Hypotheses are packaged in structures; theorems are
-- arithmetic consequences, not proofs of the Langlands correspondence.
import Init

namespace IMF.WildRamification

/-- Artin conductor = Swan conductor + (dim - dim of inertia invariants). -/
structure ConductorData where
  dim : Nat
  inv_dim : Nat
  swan : Nat
  artin : Nat
  h_inv : inv_dim ≤ dim
  h_artin : artin = swan + (dim - inv_dim)

theorem artin_ge_swan (c : ConductorData) : c.swan ≤ c.artin := by
  have := c.h_artin; omega

theorem tame_iff_swan_zero (c : ConductorData) (h : c.swan = 0) :
    c.artin = c.dim - c.inv_dim := by
  have := c.h_artin; omega

/-- Irregularity of a connection = sum of slope multiplicities. -/
structure SlopeData where
  slopes_sum : Nat
  stokes_sectors : Nat
  irregularity : Nat
  h_irr : irregularity = slopes_sum
  h_sectors : stokes_sectors = 2 * slopes_sum

theorem stokes_sectors_even (s : SlopeData) : s.stokes_sectors = 2 * s.irregularity := by
  have := s.h_irr; have := s.h_sectors; omega

end IMF.WildRamification
