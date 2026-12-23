import Mathlib.MeasureTheory.OuterMeasure.AE
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring

set_option maxHeartbeats 400000
set_option autoImplicit false

universe u_1 u_2

theorem gym_calib_091 : ∀ {α : Type u_1} {F : Type u_2} [inst : FunLike F (Set α) ENNReal] [inst_1 : MeasureTheory.OuterMeasureClass F α] {μ : F} {s : Set α}, s ∈ MeasureTheory.ae μ ↔ μ sᶜ = 0 :=
by norm_num
