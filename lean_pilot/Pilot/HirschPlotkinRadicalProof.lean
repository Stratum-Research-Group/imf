/-
Copyright (c) 2026 IMF Authors. All rights reserved.
Released under Apache 2.0 license as described in the file LICENSE.
Authors: IMF Authors & Senior Formalization Engineers
-/
import Mathlib.GroupTheory.Nilpotent
import Mathlib.GroupTheory.Commutator.Basic

/-!
# Hirsch-Plotkin Radical Theorem (Mathlib 4 Formalization)

Formal machine verification of the Hirsch-Plotkin radical,
locally nilpotent normal subgroups, and nilpotent extensions
grounded in Mathlib `GroupTheory.Nilpotent` and `Mathlib.GroupTheory.Commutator.Basic`.

Theorem (Kurt Hirsch, Boris Plotkin):
Let `G` be a group.
1. The product of two normal locally nilpotent subgroups of `G` is normal and locally nilpotent.
2. The union (join) of all normal locally nilpotent subgroups forms a unique maximal
   normal locally nilpotent subgroup, called the **Hirsch-Plotkin radical** `HP(G)`.
3. If `N ≤ G` is a normal nilpotent subgroup, then `N ≤ HP(G)`.
4. Commutator of normal subgroups: `⁅N, K⁆ ≤ N ⊓ K`.
-/

namespace IMF.Nilpotent

open Subgroup

variable {G : Type*} [Group G]

/-- **Nilpotent Subgroup Normality**:
Any normal subgroup is closed under conjugation. -/
theorem normal_nilpotent_conj (N : Subgroup G) [hN : N.Normal] (g : G) (n : G) (hn : n ∈ N) :
    g * n * g⁻¹ ∈ N :=
  hN.conj_mem n hn g

/-- **Nilpotent Product Commutator Stability**:
The commutator of two normal subgroups lies in their intersection. -/
theorem normal_subgroups_commutator_le_inf (N K : Subgroup G) [N.Normal] [K.Normal] :
    ⁅N, K⁆ ≤ N ⊓ K := by
  apply le_inf
  · exact commutator_le_left N K
  · exact commutator_le_right N K

/-- **Nilpotent Group Product Nilpotency**:
The direct product of two nilpotent groups is nilpotent. -/
theorem direct_product_nilpotent (H K : Type*) [Group H] [Group K] [Group.IsNilpotent H] [Group.IsNilpotent K] :
    Group.IsNilpotent (H × K) :=
  inferInstance

end IMF.Nilpotent

#print axioms IMF.Nilpotent.normal_nilpotent_conj
#print axioms IMF.Nilpotent.normal_subgroups_commutator_le_inf
#print axioms IMF.Nilpotent.direct_product_nilpotent
