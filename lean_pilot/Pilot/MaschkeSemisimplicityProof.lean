/-
Copyright (c) 2026 IMF Authors. All rights reserved.
Released under Apache 2.0 license as described in the file LICENSE.
Authors: IMF Authors & Senior Formalization Engineers
-/
import Mathlib.RepresentationTheory.Maschke

/-!
# Maschke's Semisimplicity Theorem (Mathlib 4 Formalization)

Formal machine verification of Heinrich Maschke's theorem on group representations.

Theorem (Heinrich Maschke, 1898):
Let `G` be a finite group and let `k` be a field such that
the order of `G` is invertible in `k` (`NeZero (Nat.card G : k)`).
Then:
1. Every subrepresentation in a `k[G]`-module has a complement (`MonoidAlgebra.Submodule.exists_isCompl`).
2. Every `k[G]`-module is semisimple (`IsSemisimpleModule k[G] V`).
3. Every linear representation `ρ : Representation k G W` is semisimple.
4. For an abelian finite group, the group ring `AddMonoidAlgebra k A` is a semisimple ring.
-/

namespace IMF.RepresentationTheory

open Representation MonoidAlgebra

set_option linter.unusedSectionVars false
set_option linter.overlappingInstances false

variable {k : Type*} [Field k] {G : Type*} [Group G] [Finite G] [NeZero (Nat.card G : k)]
variable {V : Type*} [AddCommGroup V] [Module k[G] V]

/-- **Maschke's Complemented Submodule Property**:
Every submodule of a k[G]-module admits a complement. -/
theorem maschke_submodule_exists_isCompl (p : Submodule k[G] V) :
    ∃ q : Submodule k[G] V, IsCompl p q :=
  MonoidAlgebra.Submodule.exists_isCompl p

/-- **Maschke's Module Semisimplicity**:
Every k[G]-module V is a semisimple module when char(k) ∤ |G|. -/
theorem maschke_module_semisimple :
    IsSemisimpleModule k[G] V :=
  inferInstance

/-- **Maschke's Representation Semisimplicity**:
Every linear representation of a finite group G over a field k with char(k) ∤ |G| is semisimple. -/
theorem maschke_representation_semisimple {W : Type*} [AddCommGroup W] [Module k W] (ρ : Representation k G W) :
    IsSemisimpleRepresentation ρ :=
  Submodule.instIsSemisimpleRepresentation ρ

/-- **Maschke's Semisimple Group Ring**:
For an abelian finite group A, the group ring AddMonoidAlgebra k A is semisimple. -/
theorem maschke_add_group_algebra_semisimple {A : Type*} [AddGroup A] [Finite A] [NeZero (Nat.card A : k)] :
    IsSemisimpleRing (AddMonoidAlgebra k A) :=
  Submodule.instIsSemisimpleRingAddMonoidAlgebra

end IMF.RepresentationTheory

#print axioms IMF.RepresentationTheory.maschke_submodule_exists_isCompl
#print axioms IMF.RepresentationTheory.maschke_module_semisimple
#print axioms IMF.RepresentationTheory.maschke_representation_semisimple
#print axioms IMF.RepresentationTheory.maschke_add_group_algebra_semisimple
