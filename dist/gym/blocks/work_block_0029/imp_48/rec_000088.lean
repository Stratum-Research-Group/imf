import Mathlib.Data.Set.Finite.Range
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring

set_option maxHeartbeats 400000
set_option autoImplicit false

universe u_1 u_2

theorem gym_calib_088 : ∀ {α : Type u_1} {β : Type u_2} {s : Set α}, s.Finite → ∀ (F : (i : α) → i ∈ s → β), {y | ∃ x, ∃ (hx : x ∈ s), F x hx = y}.Finite :=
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

#print axioms gym_calib_088
