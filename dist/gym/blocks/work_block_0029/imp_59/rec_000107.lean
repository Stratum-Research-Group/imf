import Mathlib.NumberTheory.HeckeRing.Defs
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring

set_option maxHeartbeats 400000
set_option autoImplicit false

universe u_1

theorem gym_calib_107 : ∀ {G : Type u_1} [inst : Group G] {Δ : Submonoid G} {H : Subgroup G}, H.toSubmonoid ≤ Δ → Δ ≤ (Subgroup.Commensurable.commensurator H).toSubmonoid → IsHeckeTriple Δ H H :=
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

#print axioms gym_calib_107
