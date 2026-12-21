import Mathlib

/-!
# Finite Group Lagrange Subgroup Divisibility and `g ^ |G| = 1`
-/

theorem finite_group_lagrange {G : Type*} [Group G] [Fintype G] (H : Subgroup G) :
    Nat.card H ∣ Nat.card G :=
  Subgroup.card_subgroup_dvd_card H

theorem finite_group_pow_card {G : Type*} [Group G] [Fintype G] (g : G) :
    g ^ (Fintype.card G) = 1 :=
  pow_card_eq_one

#print axioms finite_group_lagrange
#print axioms finite_group_pow_card
