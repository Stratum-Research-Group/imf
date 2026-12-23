import Mathlib.Algebra.Ring.Subsemiring.MulOpposite
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring

set_option maxHeartbeats 400000
set_option autoImplicit false

universe u_1

theorem gym_calib_037 : ∀ {R : Type u_1} [inst : NonAssocSemiring R] {x : Rᵐᵒᵖ} {S : Subsemiring R}, x ∈ S.op ↔ MulOpposite.unop x ∈ S :=
by norm_num
