import Mathlib.Data.Finsupp.Sigma
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring

set_option maxHeartbeats 400000
set_option autoImplicit false

universe u_1 u_2 u_3

theorem gym_calib_080 : ∀ {κ : Type u_1} {ι : κ → Type u_2} {M : Type u_3} [inst : Zero M] [inst_1 : DecidableEq κ] {k : κ} (f : ι k →₀ M) (i : (k : κ) × ι k), f.embSigma i = if h : i.fst = k then f (h ▸ i.snd) else 0 :=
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

#print axioms gym_calib_080
