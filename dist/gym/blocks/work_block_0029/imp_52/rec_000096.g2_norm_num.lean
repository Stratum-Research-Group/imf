import Mathlib.RingTheory.Extension.Presentation.Submersive
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring

set_option maxHeartbeats 400000
set_option autoImplicit false

universe u_1 u_2 u_3 u_4

theorem gym_calib_096 : ∀ {R : Type u_3} {S : Type u_4} {ι : Type u_2} {σ : Type u_1} [inst : CommRing R] [inst_1 : CommRing S] [inst_2 : Algebra R S] (P : Algebra.PreSubmersivePresentation R S ι σ) [inst_3 : Finite σ] [inst_4 : DecidableEq σ] (i j : σ), P.aevalDifferential (Pi.single i 1) j = (MvPolynomial.aeval P.val) ((MvPolynomial.pderiv (P.map j)) (P.relation i)) :=
by norm_num
