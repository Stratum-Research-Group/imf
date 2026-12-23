import Mathlib.SetTheory.Cardinal.Subfield
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring

set_option maxHeartbeats 400000
set_option autoImplicit false

universe u_1

theorem gym_calib_175 : ∀ {α : Type u_1} (s : Set α) [inst : DivisionRing α], Cardinal.mk ↥(Subfield.closure s) ≤ Max.max (Cardinal.mk ↑s) Cardinal.aleph0 :=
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

#print axioms gym_calib_175
