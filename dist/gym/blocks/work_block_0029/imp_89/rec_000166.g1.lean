import Mathlib.MeasureTheory.VectorMeasure.Variation.Basic
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring

set_option maxHeartbeats 400000
set_option autoImplicit false

universe u_1 u_2

theorem gym_calib_166 : ∀ {X : Type u_1} {V : Type u_2} {mX : MeasurableSpace X} [inst : TopologicalSpace V] [inst_1 : ENormedAddCommMonoid V] [inst_2 : T2Space V] (μ : MeasureTheory.VectorMeasure X V) (s : Set X), μ.variation s = (MeasureTheory.preVariation (fun x => ‖μ x‖ₑ) ⋯ ⋯) s :=
by sorry
