/-
Copyright (c) 2026 IMF Authors. All rights reserved.
Released under Apache 2.0 license as described in the file LICENSE.
-/
import Mathlib.Algebra.Homology.HomologicalComplex
import Mathlib.LinearAlgebra.BilinearForm.Basic

/-!
# Chain Complex Differential Composition and Self-Difference Vanishing
-/

namespace IMF.ChainComplexDifferentialFacts

open CategoryTheory CategoryTheory.Category Limits

variable {ι : Type*} {V : Type*} [Category V] [HasZeroMorphisms V]
variable {c : ComplexShape ι}

/-- Precomposing any morphism `tp` with `C.d j k` and `C.d k i` yields zero. -/
theorem coboundary_comp_differential_zero (C : HomologicalComplex V c) (i j k : ι) (tp : C.X i ⟶ C.X j) :
    let diff := tp ≫ C.d j k
    diff ≫ C.d k i = 0 := by
  dsimp
  rw [assoc, C.d_comp_d j k i, comp_zero]

/-- Subtracting an integer from itself yields zero. -/
theorem int_sub_self_zero (x : ℤ) :
    x - x = 0 :=
  sub_self x

end IMF.ChainComplexDifferentialFacts

#print axioms IMF.ChainComplexDifferentialFacts.coboundary_comp_differential_zero
#print axioms IMF.ChainComplexDifferentialFacts.int_sub_self_zero
