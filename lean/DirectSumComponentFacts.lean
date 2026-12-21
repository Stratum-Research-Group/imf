import Mathlib
import Mathlib.Algebra.DirectSum.Module
import Mathlib.LinearAlgebra.DirectSum.Finsupp

namespace IMF.DirectSumComponentFacts

/-!
# Direct Sum Component Additivity and Zero Evaluation
-/

set_option linter.unusedSectionVars false

variable {R : Type*} [Semiring R]
variable {ι : Type*} [DecidableEq ι]
variable {M : ι → Type*} [∀ i, AddCommMonoid (M i)] [∀ i, Module R (M i)]

/-- Direct sum component evaluation is additive: `(x + y) i = x i + y i`. -/
theorem direct_sum_add_component (x y : DirectSum ι (fun i => M i)) (i : ι) :
    (x + y) i = x i + y i :=
  DirectSum.add_apply x y i

/-- The zero direct sum evaluates to `0` at every component. -/
theorem direct_sum_zero_component (i : ι) :
    (0 : DirectSum ι (fun i => M i)) i = 0 :=
  DirectSum.zero_apply i

#print axioms direct_sum_add_component
#print axioms direct_sum_zero_component

end IMF.DirectSumComponentFacts
