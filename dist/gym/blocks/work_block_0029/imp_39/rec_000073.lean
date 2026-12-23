import Mathlib.NumberTheory.Rayleigh
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring

set_option maxHeartbeats 400000
set_option autoImplicit false

theorem gym_calib_073 : ∀ {r s : ℝ}, r.HolderConjugate s → {x | ∃ k, beattySeq' r k = x}ᶜ = {x | ∃ k, beattySeq s k = x} :=
by
  first
  | assumption
  | rfl
  | simp_all
  | omega
  | linarith
  | ring
  | decide
  | norm_num
  | aesop

#print axioms gym_calib_073
