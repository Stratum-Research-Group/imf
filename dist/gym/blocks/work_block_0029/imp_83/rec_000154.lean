import Mathlib.LinearAlgebra.Matrix.AbsoluteValue
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring

set_option maxHeartbeats 400000
set_option autoImplicit false

universe u_1 u_2 u_3 u_4

theorem gym_calib_154 : ∀ {R : Type u_1} {S : Type u_2} [inst : CommRing R] [Nontrivial R] [inst_2 : CommRing S] [inst_3 : LinearOrder S] [IsStrictOrderedRing S] {n : Type u_3} [inst_5 : Fintype n] [inst_6 : DecidableEq n] {ι : Type u_4} (s : Finset ι) {A : ι → Matrix n n R} {abv : AbsoluteValue R S} {x : S}, (∀ (k : ι) (i j : n), abv (A k i j) ≤ x) → abv (∑ k ∈ s, A k).det ≤ (Fintype.card n).factorial • (s.card • x) ^ Fintype.card n :=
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

#print axioms gym_calib_154
