import Mathlib.Computability.StateTransition
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring

set_option maxHeartbeats 400000
set_option autoImplicit false

universe u_1

theorem gym_calib_112 : ∀ {σ : Type u_1} {f : σ → Option σ} {a b c : σ}, StateTransition.Reaches f a b → StateTransition.Reaches f a c → StateTransition.Reaches f b c ∨ StateTransition.Reaches f c b :=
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

#print axioms gym_calib_112
