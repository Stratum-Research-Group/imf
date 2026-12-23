import Mathlib.MeasureTheory.Function.ConditionalExpectation.AEMeasurable
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring

set_option maxHeartbeats 400000
set_option autoImplicit false

universe u_1 u_2 u_3

theorem gym_calib_146 : ∀ {α : Type u_1} {β : Type u_2} {γ : Type u_3} [inst : TopologicalSpace β] {mα : MeasurableSpace α} {x : MeasurableSpace γ} {f : α → β} {μ : MeasureTheory.Measure γ} {g : γ → α}, MeasureTheory.AEStronglyMeasurable f (MeasureTheory.Measure.map g μ) → AEMeasurable g μ → MeasureTheory.AEStronglyMeasurable (f ∘ g) μ :=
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

#print axioms gym_calib_146
