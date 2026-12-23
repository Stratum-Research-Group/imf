import Mathlib.ModelTheory.Definability
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring

set_option maxHeartbeats 400000
set_option autoImplicit false

universe u_3 u_4

theorem gym_calib_074 : ∀ {M : Type u_3} {A : Set M} {L : FirstOrder.Language} [inst : L.Structure M] {α : Type u_4} {s : Set (α → M)} {L' : FirstOrder.Language} [inst_1 : L'.Structure M], A.Definable L s → ∀ (φ : L →ᴸ L') [φ.IsExpansionOn M], A.Definable L' s :=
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

#print axioms gym_calib_074
