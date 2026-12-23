import Mathlib.Data.Finsupp.Sigma
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring

set_option maxHeartbeats 400000
set_option autoImplicit false

universe u_1 u_2 u_3

theorem gym_calib_081 : ∀ {κ : Type u_1} {ι : κ → Type u_2} {M : Type u_3} [inst : Zero M] {k : κ} (f : ι k →₀ M) (i : ι k), f.embSigma ⟨k, i⟩ = f i :=
by norm_num
