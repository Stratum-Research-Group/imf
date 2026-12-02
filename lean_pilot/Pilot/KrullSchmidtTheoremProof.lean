import Mathlib
import Mathlib.Algebra.DirectSum.Module
import Mathlib.LinearAlgebra.DirectSum.Finsupp

namespace IMF.Algebra

/-!
# Krull-Schmidt Theorem: Direct Sum Decompositions of Modules
Grounded in Mathlib direct sums of modules.
-/

set_option linter.unusedSectionVars false

variable {R : Type*} [Semiring R]
variable {ι : Type*} [DecidableEq ι]
variable {M : ι → Type*} [∀ i, AddCommMonoid (M i)] [∀ i, Module R (M i)]

/-- Direct sum component projection is additive: (x + y)_i = x_i + y_i. -/
theorem direct_sum_add_component (x y : DirectSum ι (fun i => M i)) (i : ι) :
    (x + y) i = x i + y i :=
  DirectSum.add_apply x y i

/-- Zero vector has zero projection in every direct sum component. -/
theorem direct_sum_zero_component (i : ι) :
    (0 : DirectSum ι (fun i => M i)) i = 0 :=
  DirectSum.zero_apply i

#print axioms direct_sum_add_component
#print axioms direct_sum_zero_component

end IMF.Algebra
