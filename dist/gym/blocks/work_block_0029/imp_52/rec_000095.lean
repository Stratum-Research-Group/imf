import Mathlib.RingTheory.Extension.Presentation.Submersive
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring

set_option maxHeartbeats 400000
set_option autoImplicit false

universe u_1 u_2 u_3 u_4

theorem gym_calib_095 : ∀ {R : Type u_3} {S : Type u_4} {ι : Type u_2} {σ : Type u_1} [inst : CommRing R] [inst_1 : CommRing S] [inst_2 : Algebra R S] (P : Algebra.PreSubmersivePresentation R S ι σ) [Finite ι], Nat.card σ ≤ Nat.card ι :=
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

#print axioms gym_calib_095
