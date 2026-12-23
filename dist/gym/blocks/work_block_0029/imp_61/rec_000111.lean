import Mathlib.Computability.StateTransition
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring

set_option maxHeartbeats 400000
set_option autoImplicit false

universe u_1

theorem gym_calib_111 : ∀ {σ : Type u_1} {f : σ → Option σ} {a b c : σ}, f a = f b → (StateTransition.Reaches₁ f a c ↔ StateTransition.Reaches₁ f b c) :=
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

#print axioms gym_calib_111
