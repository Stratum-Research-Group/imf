/-
Copyright (c) 2026 IMF Authors. All rights reserved.
Released under Apache 2.0 license as described in the file LICENSE.
-/
import Mathlib.Analysis.Convex.Function
import Mathlib.Analysis.Convex.Mul
import Mathlib.Topology.MetricSpace.Basic

/-!
# Metric Distance Axioms and Convexity of the Square Function on `[0, ∞)`
-/

namespace IMF.MetricSpaceAndConvexityFacts

variable {X : Type*} [MetricSpace X]

/-- Two points in a metric space have zero distance iff they are equal. -/
theorem metric_dist_eq_zero (x y : X) :
    dist x y = 0 ↔ x = y :=
  dist_eq_zero

/-- Metric distance is symmetric. -/
theorem metric_dist_comm (x y : X) :
    dist x y = dist y x :=
  dist_comm x y

/-- Distinct points have strictly positive distance. -/
theorem metric_dist_pos_of_ne {x y : X} (h : x ≠ y) :
    0 < dist x y :=
  dist_pos.mpr h

/-- The quadratic function `t ↦ t²` is convex on `[0, ∞)`. -/
theorem sq_convex_on_nonneg :
    ConvexOn ℝ (Set.Ici 0) (fun (t : ℝ) => t ^ 2) :=
  convexOn_pow 2

end IMF.MetricSpaceAndConvexityFacts

#print axioms IMF.MetricSpaceAndConvexityFacts.metric_dist_eq_zero
#print axioms IMF.MetricSpaceAndConvexityFacts.metric_dist_comm
#print axioms IMF.MetricSpaceAndConvexityFacts.metric_dist_pos_of_ne
#print axioms IMF.MetricSpaceAndConvexityFacts.sq_convex_on_nonneg
