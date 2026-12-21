/-
Copyright (c) 2026 IMF Authors. All rights reserved.
Released under Apache 2.0 license as described in the file LICENSE.
-/
import Mathlib.GroupTheory.Sylow

/-!
# Sylow Subgroup Existence, Containment, Conjugacy, and Cardinality Congruence
-/

namespace IMF.SylowTheoremApplications

open Subgroup

variable {G : Type*} [Group G]

/-- Sylow's First Theorem: for every prime power `pⁿ ∣ |G|`, a subgroup of order `pⁿ` exists. -/
theorem sylow_first_theorem [Finite G] (p n : ℕ) [Fact p.Prime] (hdvd : p ^ n ∣ Nat.card G) :
    ∃ H : Subgroup G, Nat.card H = p ^ n :=
  Sylow.exists_subgroup_card_pow_prime p hdvd

/-- Every `p`-subgroup is contained in a Sylow `p`-subgroup. -/
theorem sylow_subgroup_containment (p : ℕ) {P : Subgroup G} (hP : IsPGroup p P) :
    ∃ Q : Sylow p G, P ≤ Q :=
  hP.exists_le_sylow

/-- Sylow's Second Theorem: Sylow `p`-subgroups are conjugate. -/
theorem sylow_conjugacy {p : ℕ} [Fact p.Prime] [Finite (Sylow p G)] (P Q : Sylow p G) :
    ∃ g : G, g • P = Q :=
  MulAction.exists_smul_eq G P Q

/-- Sylow's Third Theorem: the number of Sylow `p`-subgroups is `1 (mod p)`. -/
theorem sylow_card_modEq_one {p : ℕ} [Fact p.Prime] [Finite (Sylow p G)] :
    Nat.card (Sylow p G) ≡ 1 [MOD p] :=
  card_sylow_modEq_one (G := G) (p := p)

/-- The prime `p` does not divide the number of Sylow `p`-subgroups. -/
theorem sylow_not_dvd_card {p : ℕ} [Fact p.Prime] [Finite (Sylow p G)] :
    ¬ p ∣ Nat.card (Sylow p G) :=
  not_dvd_card_sylow (G := G) (p := p)

end IMF.SylowTheoremApplications

#print axioms IMF.SylowTheoremApplications.sylow_first_theorem
#print axioms IMF.SylowTheoremApplications.sylow_subgroup_containment
#print axioms IMF.SylowTheoremApplications.sylow_conjugacy
#print axioms IMF.SylowTheoremApplications.sylow_card_modEq_one
#print axioms IMF.SylowTheoremApplications.sylow_not_dvd_card
