import Mathlib.CategoryTheory.Sites.EffectiveEpimorphic
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring

set_option maxHeartbeats 400000
set_option autoImplicit false

universe u_1 u_2

theorem gym_calib_144 : ∀ {C : Type u_2} [inst : CategoryTheory.Category.{u_1, u_2} C] {X : C} (S : CategoryTheory.Sieve X), S.EffectiveEpimorphic ↔ ∀ (Y : C), CategoryTheory.Presieve.IsSheafFor (CategoryTheory.yoneda.obj Y) S.arrows :=
by norm_num
