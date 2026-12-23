import Mathlib.Algebra.Order.Group.Pointwise.Bounds
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring

set_option maxHeartbeats 400000
set_option autoImplicit false

universe u_1

theorem gym_calib_173 : ∀ {M : Type u_1} [inst : Mul M] [inst_1 : Preorder M] [MulLeftMono M] [MulRightMono M] {s t : Set M} {a b : M}, a ∈ upperBounds s → b ∈ upperBounds t → a * b ∈ upperBounds (s * t) :=
by sorry
