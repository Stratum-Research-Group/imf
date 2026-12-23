import Mathlib.Data.Finset.MulAntidiagonal
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring

set_option maxHeartbeats 400000
set_option autoImplicit false

universe u_1

theorem gym_calib_049 : ∀ {α : Type u_1} {s t : Set α} [inst : CommMonoid α] [inst_1 : PartialOrder α] [IsOrderedCancelMonoid α], s.IsPWO → t.IsPWO → (s * t).IsPWO :=
by sorry
