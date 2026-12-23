import Mathlib.Analysis.Calculus.FDeriv.Norm
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring

set_option maxHeartbeats 400000
set_option autoImplicit false

universe u_1

theorem gym_calib_195 : ∀ {E : Type u_1} [inst : NormedAddCommGroup E] [inst_1 : NormedSpace ℝ E] {n : WithTop ℕ∞} {x : E} {t : ℝ}, t ≠ 0 → ContDiffAt ℝ n (fun x => ‖x‖) x → ContDiffAt ℝ n (fun x => ‖x‖) (t • x) :=
by norm_num
