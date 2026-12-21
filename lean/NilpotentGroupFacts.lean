/-
Copyright (c) 2026 IMF Authors. All rights reserved.
Released under Apache 2.0 license as described in the file LICENSE.
-/
import Mathlib.GroupTheory.Nilpotent
import Mathlib.GroupTheory.Solvable
import Mathlib.GroupTheory.Sylow

/-!
# Finite p-Group Nilpotence and Solvability Closure Facts
-/

namespace IMF.NilpotentGroupFacts

set_option linter.style.haveILetI false

variable {G H : Type*} [Group G] [Group H]

/-- Every finite `p`-group is nilpotent. -/
theorem pgroup_is_nilpotent (p : ℕ) [Fact (Nat.Prime p)] [Finite G] (hG : IsPGroup p G) :
    Group.IsNilpotent G :=
  hG.isNilpotent

/-- Every finite `p`-group is solvable. -/
theorem pgroup_is_solvable (p : ℕ) [Fact (Nat.Prime p)] [Finite G] (hG : IsPGroup p G) :
    Group.IsSolvable G := by
  have : Group.IsNilpotent G := hG.isNilpotent
  infer_instance

/-- The direct product of two solvable groups is solvable. -/
theorem prod_is_solvable [Group.IsSolvable G] [Group.IsSolvable H] :
    Group.IsSolvable (G × H) :=
  inferInstance

/-- An extension of solvable groups is solvable. -/
theorem extension_is_solvable (N : Subgroup G) [N.Normal] [Group.IsSolvable N] [Group.IsSolvable (G ⧸ N)] :
    Group.IsSolvable G :=
  (Group.isSolvable_iff_subgroup_quotient N).mpr ⟨inferInstance, inferInstance⟩

end IMF.NilpotentGroupFacts

#print axioms IMF.NilpotentGroupFacts.pgroup_is_nilpotent
#print axioms IMF.NilpotentGroupFacts.pgroup_is_solvable
#print axioms IMF.NilpotentGroupFacts.prod_is_solvable
#print axioms IMF.NilpotentGroupFacts.extension_is_solvable
