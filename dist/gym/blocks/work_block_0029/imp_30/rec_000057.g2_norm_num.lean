import Mathlib.Data.List.Find
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring

set_option maxHeartbeats 400000
set_option autoImplicit false

universe u_1

theorem gym_calib_057 : ∀ {α : Type u_1} {p : α → Bool} {l₁ l₂ : List α}, l₁.Perm l₂ → {x | x ∈ l₁ ∧ p x = Bool.true}.Subsingleton → List.find? p l₁ = List.find? p l₂ :=
by norm_num
