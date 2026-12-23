import Mathlib.Analysis.AperiodicOrder.Delone.Basic
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring

set_option maxHeartbeats 400000
set_option autoImplicit false

universe u_1

theorem gym_calib_015 : ∀ {X : Type u_1} [inst : MetricSpace X] {D : Delone.DeloneSet X} {x : X}, x ∈ ↑D ↔ x ∈ D :=
by norm_num
