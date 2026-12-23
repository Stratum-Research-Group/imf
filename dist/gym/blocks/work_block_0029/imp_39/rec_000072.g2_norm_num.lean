import Mathlib.NumberTheory.Rayleigh
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring

set_option maxHeartbeats 400000
set_option autoImplicit false

theorem gym_calib_072 : ∀ {r s : ℝ}, r.HolderConjugate s → {x | ∃ k, beattySeq r k = x}ᶜ = {x | ∃ k, beattySeq' s k = x} :=
by norm_num
