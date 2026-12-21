/-
Copyright (c) 2026 IMF Authors. All rights reserved.
Released under Apache 2.0 license as described in the file LICENSE.
-/
import Mathlib.RepresentationTheory.Character

/-!
# Character Identities for Dual and Internal-Hom Group Representations
-/

namespace IMF.CharacterDualIdentities

open Representation CategoryTheory MonoidalCategory FDRep

set_option linter.unusedSectionVars false

variable {G k V W : Type*} [Group G] [Field k]
variable [AddCommGroup V] [Module k V] [FiniteDimensional k V]
variable [AddCommGroup W] [Module k W] [FiniteDimensional k W]
variable (ρ : Representation k G V) (σ : Representation k G W)

/-- Character of the dual representation evaluates at `g⁻¹`. -/
theorem character_dual_evaluation (g : G) :
    ρ.dual.character g = ρ.character g⁻¹ :=
  ρ.char_dual g

/-- Character of `linHom ρ σ` is `ρ.character g⁻¹ * σ.character g`. -/
theorem character_linHom_evaluation (g : G) :
    (linHom ρ σ).character g = ρ.character g⁻¹ * σ.character g :=
  Representation.char_linHom ρ σ g

/-- Characters of representations in `FDRep` are invariant under conjugation. -/
theorem fdrep_character_conj (X : FDRep k G) (g h : G) :
    X.character (h * g * h⁻¹) = X.character g :=
  FDRep.char_conj X g h

/-- Character of the dual object in `FDRep` evaluates at `g⁻¹`. -/
theorem fdrep_character_dual (X : FDRep k G) (g : G) :
    (FDRep.of (dual X.ρ)).character g = X.character g⁻¹ :=
  FDRep.char_dual X g

end IMF.CharacterDualIdentities

#print axioms IMF.CharacterDualIdentities.character_dual_evaluation
#print axioms IMF.CharacterDualIdentities.character_linHom_evaluation
#print axioms IMF.CharacterDualIdentities.fdrep_character_conj
#print axioms IMF.CharacterDualIdentities.fdrep_character_dual
