import Mathlib.Algebra.Module.ZMod
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring

set_option maxHeartbeats 400000
set_option autoImplicit false

universe u_1 u_2

theorem gym_calib_139 : ∀ {n : ℕ} {M : Type u_1} {S : Type u_2} [inst : AddCommGroup M] [inst_1 : Module (ZMod n) M] [inst_2 : SetLike S M] [AddSubgroupClass S M] {x : M} {K : S}, x ∈ K → ∀ (c : ZMod n), c • x ∈ K :=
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

#print axioms gym_calib_139
