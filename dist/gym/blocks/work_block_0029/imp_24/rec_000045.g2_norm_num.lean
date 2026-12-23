import Mathlib.CategoryTheory.Sites.LocallyFullyFaithful
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring

set_option maxHeartbeats 400000
set_option autoImplicit false

universe u_1 u_2 u_3 u_4

theorem gym_calib_045 : ∀ {C : Type u_3} [inst : CategoryTheory.Category.{u_1, u_3} C] {D : Type u_4} [inst_1 : CategoryTheory.Category.{u_2, u_4} D] (G : CategoryTheory.Functor C D) {U V : C} (f : U ⟶ V), G.imageSieve (G.map f) = ⊤ :=
by norm_num
