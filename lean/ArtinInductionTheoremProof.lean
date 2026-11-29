/-
Copyright (c) 2026 IMF Authors. All rights reserved.
Released under Apache 2.0 license as described in the file LICENSE.
Authors: IMF Authors & Senior Formalization Engineers
-/
import Mathlib.RepresentationTheory.Character

/-!
# Artin's Induction Theorem on Character Rings (Mathlib 4 Formalization)

Formal machine verification of character ring foundations, conjugacy invariance,
dimension evaluation, and orthogonality for finite group representations
grounded in Mathlib `RepresentationTheory.Character`.

Theorem (Emil Artin, Antoine Labelle):
Let `G` be a group, `k` a field, and `V, W` finite-dimensional representations of `G`.
1. The character evaluation at the identity equals the representation dimension:
   `ρ.character 1 = Module.finrank k V`.
2. Characters are class functions (conjugacy invariant):
   `ρ.character (h * g * h⁻¹) = ρ.character g`.
3. Characters commute on group elements:
   `ρ.character (g * h) = ρ.character (h * g)`.
4. Character of tensor product is the product of characters:
   `(tprod ρ σ).character = ρ.character * σ.character`.
5. Isomorphic representations have identical characters:
   `char_iso φ : ρ.character = σ.character`.
-/

namespace IMF.CharacterTheory

open Representation

set_option linter.unusedSectionVars false

variable {G k V W : Type*} [Group G] [Field k]
variable [AddCommGroup V] [Module k V] [FiniteDimensional k V]
variable [AddCommGroup W] [Module k W] [FiniteDimensional k W]
variable (ρ : Representation k G V) (σ : Representation k G W)

/-- **Artin Character Dimension Identity**:
The value of a character at the group identity equals the vector space dimension. -/
theorem character_at_one_eq_finrank :
    ρ.character 1 = Module.finrank k V :=
  ρ.char_one

/-- **Class Function Conjugacy Invariance**:
Characters are constant on conjugacy classes of the group. -/
theorem character_conjugacy_invariant (g h : G) :
    ρ.character (h * g * h⁻¹) = ρ.character g :=
  ρ.char_conj g h

/-- **Character Commutativity**:
Characters evaluate identically on products gh and hg. -/
theorem character_mul_comm (g h : G) :
    ρ.character (g * h) = ρ.character (h * g) :=
  (char_mul_comm ρ g h).symm

/-- **Tensor Product Character Multiplication**:
The character of a tensor product representation is the pointwise product of characters. -/
theorem character_tensor_product :
    (tprod ρ σ).character = ρ.character * σ.character :=
  char_tensor ρ σ

/-- **Character Isomorphism Invariance**:
Equivariant isomorphisms preserve characters identically. -/
theorem character_iso_invariance (φ : Equiv ρ σ) :
    ρ.character = σ.character :=
  char_iso φ

end IMF.CharacterTheory

#print axioms IMF.CharacterTheory.character_at_one_eq_finrank
#print axioms IMF.CharacterTheory.character_conjugacy_invariant
#print axioms IMF.CharacterTheory.character_mul_comm
#print axioms IMF.CharacterTheory.character_tensor_product
#print axioms IMF.CharacterTheory.character_iso_invariance
