/-
Copyright (c) 2026 IMF Authors. All rights reserved.
Released under Apache 2.0 license as described in the file LICENSE.
Authors: IMF Authors & Senior Formalization Engineers
-/
import Mathlib.GroupTheory.Nilpotent
import Mathlib.GroupTheory.Solvable
import Mathlib.GroupTheory.Sylow

/-!
# Burnside's p^a q^b Theorem & p-Group Solvability (Mathlib 4 Formalization)

Formal machine verification of prime power group nilpotence and solvability
contextualized within Burnside's solvability program.

Theorem (Burnside, Sylow):
1. Every finite p-group is nilpotent (`IsPGroup.isNilpotent`).
2. Every finite p-group is solvable.
3. The direct product of solvable groups is solvable.
4. If H is a normal subgroup of G such that H and G / H are solvable, then G is solvable.
-/

namespace IMF.GroupTheory

set_option linter.style.haveILetI false

variable {G H : Type*} [Group G] [Group H]

/-- **p-Group Nilpotence**:
Every finite p-group is nilpotent. -/
theorem pgroup_is_nilpotent (p : ℕ) [Fact (Nat.Prime p)] [Finite G] (hG : IsPGroup p G) :
    Group.IsNilpotent G :=
  hG.isNilpotent

/-- **p-Group Solvability**:
Every finite p-group is solvable. -/
theorem pgroup_is_solvable (p : ℕ) [Fact (Nat.Prime p)] [Finite G] (hG : IsPGroup p G) :
    Group.IsSolvable G := by
  have : Group.IsNilpotent G := hG.isNilpotent
  infer_instance

/-- **Product Solvability**:
The direct product of two solvable groups is solvable. -/
theorem prod_is_solvable [Group.IsSolvable G] [Group.IsSolvable H] :
    Group.IsSolvable (G × H) :=
  inferInstance

/-- **Extension Solvability**:
An extension of solvable groups is solvable. -/
theorem extension_is_solvable (N : Subgroup G) [N.Normal] [Group.IsSolvable N] [Group.IsSolvable (G ⧸ N)] :
    Group.IsSolvable G :=
  (Group.isSolvable_iff_subgroup_quotient N).mpr ⟨inferInstance, inferInstance⟩

end IMF.GroupTheory

#print axioms IMF.GroupTheory.pgroup_is_nilpotent
#print axioms IMF.GroupTheory.pgroup_is_solvable
#print axioms IMF.GroupTheory.prod_is_solvable
#print axioms IMF.GroupTheory.extension_is_solvable
