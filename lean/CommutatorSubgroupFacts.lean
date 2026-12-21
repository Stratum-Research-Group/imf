/-
Copyright (c) 2026 IMF Authors. All rights reserved.
Released under Apache 2.0 license as described in the file LICENSE.
-/
import Mathlib.GroupTheory.Nilpotent
import Mathlib.GroupTheory.Commutator.Basic

/-!
# Normal Subgroup Conjugation, Commutator Containment, and Nilpotent Direct Products
-/

namespace IMF.CommutatorSubgroupFacts

open Subgroup

variable {G : Type*} [Group G]

/-- Any normal subgroup is closed under conjugation. -/
theorem normal_subgroup_conj_mem (N : Subgroup G) [hN : N.Normal] (g : G) (n : G) (hn : n ∈ N) :
    g * n * g⁻¹ ∈ N :=
  hN.conj_mem n hn g

/-- The commutator `⁅N, K⁆` of two normal subgroups lies in `N ⊓ K`. -/
theorem normal_subgroups_commutator_le_inf (N K : Subgroup G) [N.Normal] [K.Normal] :
    ⁅N, K⁆ ≤ N ⊓ K := by
  apply le_inf
  · exact commutator_le_left N K
  · exact commutator_le_right N K

/-- The direct product of two nilpotent groups is nilpotent. -/
theorem direct_product_nilpotent (H K : Type*) [Group H] [Group K] [Group.IsNilpotent H] [Group.IsNilpotent K] :
    Group.IsNilpotent (H × K) :=
  inferInstance

end IMF.CommutatorSubgroupFacts

#print axioms IMF.CommutatorSubgroupFacts.normal_subgroup_conj_mem
#print axioms IMF.CommutatorSubgroupFacts.normal_subgroups_commutator_le_inf
#print axioms IMF.CommutatorSubgroupFacts.direct_product_nilpotent
