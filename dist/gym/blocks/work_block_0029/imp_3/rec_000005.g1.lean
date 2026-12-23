import Mathlib.RingTheory.Perfectoid.Untilt
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring

set_option maxHeartbeats 400000
set_option autoImplicit false

universe u_1

theorem gym_calib_005 : ∀ {O : Type u_1} [inst : CommRing O] {p : ℕ} [inst_1 : Fact (Nat.Prime p)] [inst_2 : Fact ¬IsUnit ↑p] [inst_3 : IsAdicComplete (Ideal.span {↑p}) O] (x : PreTilt O p), (Ideal.Quotient.mk (Ideal.span {↑p})) (PreTilt.untilt x) = (PreTilt.coeff 0) x :=
by sorry
