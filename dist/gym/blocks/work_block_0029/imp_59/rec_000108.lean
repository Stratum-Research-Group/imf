import Mathlib.NumberTheory.HeckeRing.Defs
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring

set_option maxHeartbeats 400000
set_option autoImplicit false

universe u_1

theorem gym_calib_108 : ∀ {G : Type u_1} [inst : Group G] {Δ : Submonoid G} {H₁ : Subgroup G} (H₂ : Subgroup G) [IsHeckeTriple Δ H₁ H₂] {x : G}, x ∈ H₁ → x ∈ Δ :=
by
  first
  | assumption
  | rfl
  | simp_all
  | omega
  | linarith
  | ring
  | decide
  | norm_num
  | aesop

#print axioms gym_calib_108
