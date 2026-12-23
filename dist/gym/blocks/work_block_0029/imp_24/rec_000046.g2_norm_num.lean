import Mathlib.CategoryTheory.Sites.LocallyFullyFaithful
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring

set_option maxHeartbeats 400000
set_option autoImplicit false

universe u_1 u_2

theorem gym_calib_046 : ∀ {C : Type u_2} [inst : CategoryTheory.Category.{u_1, u_2} C] {U V : C} (f : U ⟶ V), CategoryTheory.Sieve.equalizer f f = ⊤ :=
by norm_num
