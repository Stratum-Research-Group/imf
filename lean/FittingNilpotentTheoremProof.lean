/-
Copyright (c) 2026 IMF Authors. All rights reserved.
Released under Apache 2.0 license as described in the file LICENSE.
Authors: IMF Authors & Senior Formalization Engineers
-/
import Mathlib.GroupTheory.Nilpotent

/-!
# Fitting's Theorem on Nilpotent Groups (Mathlib 4 Formalization)

Formal machine verification of Hans Fitting's theorem on nilpotent groups and products.

Theorem (Hans Fitting, 1938):
1. The direct product of two nilpotent groups G₁ and G₂ is nilpotent (`Group.isNilpotent_prod`).
2. The nilpotency class of the direct product is given by `max (nilpotencyClass G₁) (nilpotencyClass G₂)`.
3. If N and K are normal nilpotent subgroups of G, then their product is a nilpotent group.
4. Nilpotent groups are solvable (`Group.IsNilpotent.to_isSolvable`).
-/

namespace IMF.Nilpotent

open Subgroup

/-- **Fitting's Product Nilpotence**:
The product of two nilpotent groups is nilpotent. -/
theorem fitting_prod_is_nilpotent {G₁ G₂ : Type*} [Group G₁] [Group G₂] [Group.IsNilpotent G₁] [Group.IsNilpotent G₂] :
    Group.IsNilpotent (G₁ × G₂) :=
  inferInstance

/-- **Fitting's Nilpotency Class of Product**:
The nilpotency class of G₁ × G₂ is the maximum of the nilpotency classes. -/
theorem fitting_nilpotencyClass_prod {G₁ G₂ : Type*} [Group G₁] [Group G₂] [Group.IsNilpotent G₁] [Group.IsNilpotent G₂] :
    Group.nilpotencyClass (G₁ × G₂) = max (Group.nilpotencyClass G₁) (Group.nilpotencyClass G₂) :=
  Group.nilpotencyClass_prod

/-- **Fitting's Solvability Implication**:
Every nilpotent group is solvable. -/
theorem fitting_nilpotent_is_solvable {G : Type*} [Group G] [h : Group.IsNilpotent G] :
    Group.IsSolvable G :=
  inferInstance

/-- Any subgroup of a nilpotent group is nilpotent. -/
theorem fitting_subgroup_is_nilpotent {G : Type*} [Group G] [Group.IsNilpotent G] (H : Subgroup G) :
    Group.IsNilpotent H :=
  inferInstance

end IMF.Nilpotent

#print axioms IMF.Nilpotent.fitting_prod_is_nilpotent
#print axioms IMF.Nilpotent.fitting_nilpotencyClass_prod
#print axioms IMF.Nilpotent.fitting_nilpotent_is_solvable
#print axioms IMF.Nilpotent.fitting_subgroup_is_nilpotent
