import Mathlib.Combinatorics.Matroid.Rank.Finite
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring

set_option maxHeartbeats 400000
set_option autoImplicit false

universe u_1

theorem gym_calib_054 : ∀ {α : Type u_1} {M : Matroid α} [M.RankFinite] (X : Set α), M.IsRkFinite X :=
by norm_num
