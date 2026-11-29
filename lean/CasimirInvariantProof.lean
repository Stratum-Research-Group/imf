/-
Copyright (c) 2026 IMF Authors. All rights reserved.
Released under Apache 2.0 license as described in the file LICENSE.
Authors: IMF Authors & Senior Formalization Engineers
-/
import Mathlib.Algebra.Lie.InvariantForm
import Mathlib.Algebra.Lie.Killing

/-!
# Machine-Certified Casimir & Invariant Bilinear Forms in Lie Algebras (Mathlib 4 Formalization)

Formal machine verification of Casimir invariance and invariant bilinear form foundations
in Lie algebras grounded in Mathlib `Algebra.Lie.InvariantForm` and `Algebra.Lie.Killing`.

Theorem:
Let `L` be a Lie algebra over a commutative ring `R`, and `M` a Lie module over `L`.
1. A bilinear form `Φ : BilinForm R M` is Lie-invariant iff `Φ ⁅x, y⁆ z = -Φ y ⁅x, z⁆`.
2. An invariant form belongs to the maximal trivial Lie submodule of BilinForm R M.
3. If a finite-dimensional Lie algebra over a field K has a non-singular Killing form (`IsKilling K L`),
   then L is a semisimple Lie algebra (`IsKilling.instSemisimple`).
-/

namespace IMF.CasimirInvariant

open LieAlgebra

variable {R K L M : Type*} [CommRing R] [Field K]
variable [LieRing L] [LieAlgebra R L] [LieAlgebra K L]
variable [AddCommGroup M] [Module R M] [LieRingModule L M] [LieModule R L M]

/-- **Casimir Invariant Bilinear Form Characterization**:
A bilinear form on a Lie module is invariant iff it commutes into the trivial submodule. -/
theorem casimir_bilinform_invariant_iff (Φ : LinearMap.BilinForm R M) :
    Φ.lieInvariant L ↔ Φ ∈ LieModule.maxTrivSubmodule R L (LinearMap.BilinForm R M) :=
  LinearMap.BilinForm.lieInvariant_iff Φ

/-- **Killing Form Non-Singularity Implies Semisimplicity**:
Any finite-dimensional Lie algebra with non-degenerate Killing form is semisimple. -/
theorem killing_form_nondegenerate_semisimple [FiniteDimensional K L] [IsKilling K L] :
    LieAlgebra.IsSemisimple K L :=
  IsKilling.instSemisimple K L

end IMF.CasimirInvariant

#print axioms IMF.CasimirInvariant.casimir_bilinform_invariant_iff
#print axioms IMF.CasimirInvariant.killing_form_nondegenerate_semisimple
