import Mathlib.Logic.Hydra
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring

set_option maxHeartbeats 400000
set_option autoImplicit false

universe u_1

theorem gym_calib_125 : ∀ {α : Type u_1} {r : α → α → Prop} {s : Multiset α} {x : α}, (∀ x' ∈ s, r x' x) → Relation.CutExpand r s {x} :=
by norm_num
