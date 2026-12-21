/-
Copyright (c) 2026 IMF Authors. All rights reserved.
Released under Apache 2.0 license as described in the file LICENSE.
-/
import Mathlib.RepresentationTheory.Character

/-!
# Finite-Dimensional Group Representation Character Identities
-/

namespace IMF.CharacterIdentities

open Representation

set_option linter.unusedSectionVars false

variable {G k V W : Type*} [Group G] [Field k]
variable [AddCommGroup V] [Module k V] [FiniteDimensional k V]
variable [AddCommGroup W] [Module k W] [FiniteDimensional k W]
variable (ρ : Representation k G V) (σ : Representation k G W)

/-- Character evaluation at the group identity equals `finrank`. -/
theorem character_at_one_eq_finrank :
    ρ.character 1 = Module.finrank k V :=
  ρ.char_one

/-- Characters are constant on conjugacy classes. -/
theorem character_conjugacy_invariant (g h : G) :
    ρ.character (h * g * h⁻¹) = ρ.character g :=
  ρ.char_conj g h

/-- Characters commute on products `g * h` and `h * g`. -/
theorem character_mul_comm (g h : G) :
    ρ.character (g * h) = ρ.character (h * g) :=
  (char_mul_comm ρ g h).symm

/-- Character of a tensor product representation is the product of characters. -/
theorem character_tensor_product :
    (tprod ρ σ).character = ρ.character * σ.character :=
  char_tensor ρ σ

/-- Equivariant isomorphisms preserve characters. -/
theorem character_iso_invariance (φ : Equiv ρ σ) :
    ρ.character = σ.character :=
  char_iso φ

end IMF.CharacterIdentities

#print axioms IMF.CharacterIdentities.character_at_one_eq_finrank
#print axioms IMF.CharacterIdentities.character_conjugacy_invariant
#print axioms IMF.CharacterIdentities.character_mul_comm
#print axioms IMF.CharacterIdentities.character_tensor_product
#print axioms IMF.CharacterIdentities.character_iso_invariance
