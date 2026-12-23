import Mathlib.Data.Finsupp.SMul
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring

set_option maxHeartbeats 400000
set_option autoImplicit false

universe u_1 u_2 u_3

theorem gym_calib_077 : ∀ {α : Type u_1} {M : Type u_2} {R : Type u_3} [inst : Zero M] [inst_1 : MonoidWithZero R] [inst_2 : MulActionWithZero R M] (a b : α) (f : α → M) (r : R), (Finsupp.single a r) b • f a = (Finsupp.single a (r • f b)) b :=
by norm_num
