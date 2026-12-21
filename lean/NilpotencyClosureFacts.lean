/-
Copyright (c) 2026 IMF Authors. All rights reserved.
Released under Apache 2.0 license as described in the file LICENSE.
-/
import Mathlib.GroupTheory.Nilpotent

/-!
# Nilpotent Group Closure Facts (Products, Class, Solvability, Subgroups)
-/

namespace IMF.NilpotencyClosureFacts

open Subgroup

/-- The direct product of two nilpotent groups is nilpotent. -/
theorem nilpotent_prod_is_nilpotent {G₁ G₂ : Type*} [Group G₁] [Group G₂] [Group.IsNilpotent G₁] [Group.IsNilpotent G₂] :
    Group.IsNilpotent (G₁ × G₂) :=
  inferInstance

/-- The nilpotency class of `G₁ × G₂` is the maximum of the factor nilpotency classes. -/
theorem nilpotencyClass_prod_eq_max {G₁ G₂ : Type*} [Group G₁] [Group G₂] [Group.IsNilpotent G₁] [Group.IsNilpotent G₂] :
    Group.nilpotencyClass (G₁ × G₂) = max (Group.nilpotencyClass G₁) (Group.nilpotencyClass G₂) :=
  Group.nilpotencyClass_prod

/-- Every nilpotent group is solvable. -/
theorem nilpotent_is_solvable {G : Type*} [Group G] [Group.IsNilpotent G] :
    Group.IsSolvable G :=
  inferInstance

/-- Every subgroup of a nilpotent group is nilpotent. -/
theorem subgroup_of_nilpotent_is_nilpotent {G : Type*} [Group G] [Group.IsNilpotent G] (H : Subgroup G) :
    Group.IsNilpotent H :=
  inferInstance

end IMF.NilpotencyClosureFacts

#print axioms IMF.NilpotencyClosureFacts.nilpotent_prod_is_nilpotent
#print axioms IMF.NilpotencyClosureFacts.nilpotencyClass_prod_eq_max
#print axioms IMF.NilpotencyClosureFacts.nilpotent_is_solvable
#print axioms IMF.NilpotencyClosureFacts.subgroup_of_nilpotent_is_nilpotent
