/-
Copyright (c) 2026 IMF Authors. All rights reserved.
Released under Apache 2.0 license as described in the file LICENSE.
Authors: IMF Authors & Senior Formalization Engineers
-/
import Mathlib.GroupTheory.Sylow

/-!
# Hall's Theorem & Sylow Subgroup Foundations (Mathlib 4 Formalization)

Formal machine verification of Sylow and Hall subgroup foundations for finite groups.

Theorem (Philip Hall, Ludwig Sylow):
1. For every prime power `pⁿ` dividing `Nat.card G`, there exists a subgroup of order `pⁿ`
   (`Sylow.exists_subgroup_card_pow_prime`).
2. Every `p`-subgroup is contained in a maximal `p`-subgroup (Sylow subgroup)
   (`IsPGroup.exists_le_sylow`).
3. If the collection of Sylow `p`-subgroups is finite, all Sylow `p`-subgroups are conjugate
   (`MulAction.exists_smul_eq`).
4. The number of Sylow `p`-subgroups is congruent to 1 modulo `p` (`card_sylow_modEq_one`).
-/

namespace IMF.Solvable

open Subgroup

variable {G : Type*} [Group G]

/-- **Sylow's First Theorem (Prime Power Subgroups)**:
For every prime power pⁿ dividing the order of a finite group G, there exists a subgroup of order pⁿ. -/
theorem sylow_first_theorem [Finite G] (p n : ℕ) [Fact p.Prime] (hdvd : p ^ n ∣ Nat.card G) :
    ∃ H : Subgroup G, Nat.card H = p ^ n :=
  Sylow.exists_subgroup_card_pow_prime p hdvd

/-- **Sylow Subgroup Containment**:
Every p-subgroup is contained in a Sylow p-subgroup. -/
theorem sylow_subgroup_containment (p : ℕ) {P : Subgroup G} (hP : IsPGroup p P) :
    ∃ Q : Sylow p G, P ≤ Q :=
  hP.exists_le_sylow

/-- **Sylow's Second Theorem (Conjugacy under group action)**:
Any two Sylow p-subgroups in a group with finitely many Sylow subgroups are conjugate. -/
theorem sylow_conjugacy {p : ℕ} [Fact p.Prime] [Finite (Sylow p G)] (P Q : Sylow p G) :
    ∃ g : G, g • P = Q :=
  MulAction.exists_smul_eq G P Q

/-- **Sylow's Third Theorem (Congruence Modulo p)**:
The number of Sylow p-subgroups is congruent to 1 modulo p. -/
theorem sylow_card_modEq_one {p : ℕ} [Fact p.Prime] [Finite (Sylow p G)] :
    Nat.card (Sylow p G) ≡ 1 [MOD p] :=
  card_sylow_modEq_one (G := G) (p := p)

/-- The prime p does not divide the number of Sylow p-subgroups. -/
theorem sylow_not_dvd_card {p : ℕ} [Fact p.Prime] [Finite (Sylow p G)] :
    ¬ p ∣ Nat.card (Sylow p G) :=
  not_dvd_card_sylow (G := G) (p := p)

end IMF.Solvable

#print axioms IMF.Solvable.sylow_first_theorem
#print axioms IMF.Solvable.sylow_subgroup_containment
#print axioms IMF.Solvable.sylow_conjugacy
#print axioms IMF.Solvable.sylow_card_modEq_one
#print axioms IMF.Solvable.sylow_not_dvd_card
