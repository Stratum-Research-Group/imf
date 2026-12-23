import Mathlib.RingTheory.Localization.Pi
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring

set_option maxHeartbeats 400000
set_option autoImplicit false

universe u_1 u_2 u_3

theorem gym_calib_155 : ∀ {ι : Type u_1} (R : ι → Type u_2) [inst : (i : ι) → CommSemiring (R i)] (S' : Type u_3) [inst_1 : CommSemiring S'] [inst_2 : Algebra ((i : ι) → R i) S'] (M : Submonoid ((i : ι) → R i)) [Finite ι], IsLocalization M S' ↔ IsLocalization (Submonoid.pi Set.univ fun i => Submonoid.map (Pi.evalRingHom R i) M) S' :=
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

#print axioms gym_calib_155
