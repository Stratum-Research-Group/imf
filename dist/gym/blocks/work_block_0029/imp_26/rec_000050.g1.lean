import Mathlib.Data.Finset.MulAntidiagonal
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring

set_option maxHeartbeats 400000
set_option autoImplicit false

universe u_1

theorem gym_calib_050 : ∀ {α : Type u_1} {s t : Set α} [inst : CommMonoid α] [inst_1 : LinearOrder α] [IsOrderedCancelMonoid α], s.IsWF → t.IsWF → (s * t).IsWF :=
by sorry
