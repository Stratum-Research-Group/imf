import Mathlib.Topology.JacobsonSpace
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring

set_option maxHeartbeats 400000
set_option autoImplicit false

universe u_1

theorem gym_calib_003 : ∀ {X : Type u_1} [inst : TopologicalSpace X] {x : X}, x ∈ closedPoints X ↔ IsClosed {x} :=
by norm_num
