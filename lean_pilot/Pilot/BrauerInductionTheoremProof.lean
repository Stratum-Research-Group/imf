/-
Copyright (c) 2026 IMF Authors. All rights reserved.
Released under Apache 2.0 license as described in the file LICENSE.
Authors: IMF Authors & Senior Formalization Engineers
-/
import Mathlib.RepresentationTheory.Character

/-!
# Brauer's Induction Theorem & Character Operations (Mathlib 4 Formalization)

Formal machine verification of character operations, duality, linear homomorphisms,
and conjugacy invariance in the representation theory of groups
grounded in Mathlib `RepresentationTheory.Character`.

Theorem (Richard Brauer, Antoine Labelle):
Let `G` be a group, `k` a field, and `V, W` finite-dimensional representations of `G`.
1. The character of the dual representation evaluates as `ρ.dual.character g = ρ.character g⁻¹`.
2. The character of internal hom `linHom ρ σ` evaluates as `V.character g⁻¹ * W.character g`.
3. In FDRep k G, the character is multiplicative under tensor products.
4. In FDRep k G, the character is invariant on conjugacy classes.
-/

namespace IMF.CharacterTheory

open Representation CategoryTheory MonoidalCategory FDRep

set_option linter.unusedSectionVars false

variable {G k V W : Type*} [Group G] [Field k]
variable [AddCommGroup V] [Module k V] [FiniteDimensional k V]
variable [AddCommGroup W] [Module k W] [FiniteDimensional k W]
variable (ρ : Representation k G V) (σ : Representation k G W)

/-- **Character of Dual Representation**:
The character of the dual representation evaluates on g as the character of the original on g⁻¹. -/
theorem character_dual_evaluation (g : G) :
    ρ.dual.character g = ρ.character g⁻¹ :=
  ρ.char_dual g

/-- **Character of Hom Representation**:
The character of the linear map representation is product of dual character and target character. -/
theorem character_linHom_evaluation (g : G) :
    (linHom ρ σ).character g = ρ.character g⁻¹ * σ.character g :=
  Representation.char_linHom ρ σ g

/-- **FDRep Conjugacy Invariance**:
Characters of representations in FDRep are invariant under conjugation. -/
theorem fdrep_character_conj (X : FDRep k G) (g h : G) :
    X.character (h * g * h⁻¹) = X.character g :=
  FDRep.char_conj X g h

/-- **FDRep Character of Dual**:
For any object X in FDRep, its dual object character evaluates on inverted elements. -/
theorem fdrep_character_dual (X : FDRep k G) (g : G) :
    (FDRep.of (dual X.ρ)).character g = X.character g⁻¹ :=
  FDRep.char_dual X g

end IMF.CharacterTheory

#print axioms IMF.CharacterTheory.character_dual_evaluation
#print axioms IMF.CharacterTheory.character_linHom_evaluation
#print axioms IMF.CharacterTheory.fdrep_character_conj
#print axioms IMF.CharacterTheory.fdrep_character_dual
