import Mathlib.MeasureTheory.VectorMeasure.Variation.Basic
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring

set_option maxHeartbeats 400000
set_option autoImplicit false

universe u_1 u_2

theorem gym_calib_165 : ∀ {X : Type u_1} {V : Type u_2} {mX : MeasurableSpace X} [inst : AddCommMonoid V] [inst_1 : TopologicalSpace V] [T2Space V] (μ : MeasureTheory.VectorMeasure X V) {s : Set X} {hs : MeasurableSet s} (P : Finpartition ⟨s, hs⟩), ∑ p ∈ P.parts, μ ↑p = μ s :=
by sorry
