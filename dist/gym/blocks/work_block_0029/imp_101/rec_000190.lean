import Mathlib.Algebra.Group.Semiconj.Defs
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring

set_option maxHeartbeats 400000
set_option autoImplicit false

universe u_1

theorem gym_calib_190 : ∀ {S : Type u_1} [inst : Semigroup S] {a x y x' y' : S}, SemiconjBy a x y → SemiconjBy a x' y' → SemiconjBy a (x * x') (y * y') :=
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

#print axioms gym_calib_190
