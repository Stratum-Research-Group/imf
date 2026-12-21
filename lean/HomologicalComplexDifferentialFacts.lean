/-
Copyright (c) 2026 IMF Authors. All rights reserved.
Released under Apache 2.0 license as described in the file LICENSE.
-/
import Mathlib.Algebra.Homology.HomologicalComplex

/-!
# Homological Complex Differential Nilpotence and Chain Map Commutativity
-/

namespace IMF.HomologicalComplexFacts

open CategoryTheory CategoryTheory.Category Limits

variable {ι : Type*} {V : Type*} [Category V] [HasZeroMorphisms V]
variable {c : ComplexShape ι}

/-- Successive differentials in a `HomologicalComplex` compose to zero. -/
theorem differential_comp_zero (C : HomologicalComplex V c) (i j k : ι) :
    C.d i j ≫ C.d j k = 0 :=
  C.d_comp_d i j k

/-- Composing a morphism with `C.d j k ≫ C.d k i` yields zero. -/
theorem morphism_comp_differential_sq_zero (C : HomologicalComplex V c) (i j k : ι) (α : C.X i ⟶ C.X j) :
    α ≫ (C.d j k ≫ C.d k i) = 0 := by
  rw [C.d_comp_d j k i, comp_zero]

/-- A morphism of `HomologicalComplex`es commutes with differentials. -/
theorem chain_map_commutes_with_d (C D : HomologicalComplex V c) (f : C ⟶ D) (i j : ι) :
    C.d i j ≫ f.f j = f.f i ≫ D.d i j :=
  (HomologicalComplex.Hom.comm f i j).symm

end IMF.HomologicalComplexFacts

#print axioms IMF.HomologicalComplexFacts.differential_comp_zero
#print axioms IMF.HomologicalComplexFacts.morphism_comp_differential_sq_zero
#print axioms IMF.HomologicalComplexFacts.chain_map_commutes_with_d
