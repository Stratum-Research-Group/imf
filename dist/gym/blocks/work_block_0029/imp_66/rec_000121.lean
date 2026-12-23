import Mathlib.Combinatorics.KatonaCircle
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring

set_option maxHeartbeats 400000
set_option autoImplicit false

universe u_1

theorem gym_calib_121 : ∀ {X : Type u_1} [inst : Fintype X] {f : Numbering X} {s t : Finset X}, f.IsPrefix s → f.IsPrefix t → s.card ≤ t.card → s ⊆ t :=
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

#print axioms gym_calib_121
