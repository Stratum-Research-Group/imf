import Mathlib.Algebra.Module.ZMod
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring

set_option maxHeartbeats 400000
set_option autoImplicit false

universe u_1 u_2 u_3

theorem gym_calib_138 : ∀ {n : ℕ} {M : Type u_1} {M₁ : Type u_2} {F : Type u_3} [inst : AddCommGroup M] [inst_1 : AddCommGroup M₁] [inst_2 : FunLike F M M₁] [AddMonoidHomClass F M M₁] [inst_4 : Module (ZMod n) M] [inst_5 : Module (ZMod n) M₁] (f : F) (c : ZMod n) (x : M), f (c • x) = c • f x :=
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

#print axioms gym_calib_138
