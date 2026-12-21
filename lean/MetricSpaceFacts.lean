/-
Copyright (c) 2026 IMF Authors. All rights reserved.
Released under Apache 2.0 license as described in the file LICENSE.
-/
import Mathlib.Topology.MetricSpace.Cauchy
import Mathlib.Analysis.Normed.Group.Basic

/-!
# Metric Space Triangle Inequality, Cauchy Convergence, and Real Distributivity
-/

namespace IMF.MetricSpaceFacts

variable {X : Type*} [MetricSpace X]

/-- The metric distance satisfies the triangle inequality. -/
theorem metric_dist_triangle (x y z : X) :
    dist x z ≤ dist x y + dist y z :=
  dist_triangle x y z

/-- Every Cauchy sequence in a complete metric space converges. -/
theorem complete_space_cauchy_seq_converges [CompleteSpace X] {u : ℕ → X} (hu : CauchySeq u) :
    ∃ x : X, Filter.Tendsto u Filter.atTop (nhds x) :=
  cauchySeq_tendsto_of_complete hu

/-- Real multiplication distributes over addition. -/
theorem real_mul_add_distrib (v t₁ t₂ : ℝ) :
    v * (t₁ + t₂) = v * t₁ + v * t₂ := by
  ring

end IMF.MetricSpaceFacts

#print axioms IMF.MetricSpaceFacts.metric_dist_triangle
#print axioms IMF.MetricSpaceFacts.complete_space_cauchy_seq_converges
#print axioms IMF.MetricSpaceFacts.real_mul_add_distrib
