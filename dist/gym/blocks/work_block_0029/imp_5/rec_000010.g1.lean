import Mathlib.GroupTheory.Perm.Sign
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring

set_option maxHeartbeats 400000
set_option autoImplicit false

universe u_1

theorem gym_calib_010 : ∀ {α : Type u_1} [inst : DecidableEq α] [Finite α], Submonoid.closure {σ | σ.IsSwap} = ⊤ :=
by sorry
