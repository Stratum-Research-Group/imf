import Mathlib.Data.List.Find
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring

set_option maxHeartbeats 400000
set_option autoImplicit false

universe u_1

theorem gym_calib_058 : ∀ {α : Type u_1} {p₁ p₂ : α → Bool} {l : List α}, (∀ x ∈ l, p₁ x = p₂ x) → List.find? p₁ l = List.find? p₂ l :=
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

#print axioms gym_calib_058
