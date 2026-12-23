import Mathlib.Logic.Hydra
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring

set_option maxHeartbeats 400000
set_option autoImplicit false

universe u_1

theorem gym_calib_124 : ∀ {α : Type u_1} {r : α → α → Prop} [inst : DecidableEq α] [Std.Irrefl r], Relation.CutExpand r ≤ InvImage (Finsupp.Lex (rᶜ ⊓ fun x1 x2 => x1 ≠ x2) fun x1 x2 => x1 < x2) ⇑Multiset.toFinsupp :=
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

#print axioms gym_calib_124
