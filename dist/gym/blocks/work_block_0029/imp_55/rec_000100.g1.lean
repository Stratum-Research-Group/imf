import Mathlib.CategoryTheory.Presentable.StrongGenerator
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring

set_option maxHeartbeats 400000
set_option autoImplicit false

universe u_1 u_2 u_3 u_4 u_5

theorem gym_calib_100 : ∀ {C : Type u_5} [inst : CategoryTheory.Category.{u_3, u_5} C] [CategoryTheory.LocallySmall.{u_1, u_3, u_5} C] {J : Type u_4} [inst_2 : CategoryTheory.Category.{u_2, u_4} J] [CategoryTheory.EssentiallySmall.{u_1, u_2, u_4} J] (F : CategoryTheory.Functor J C) [F.IsDense] (κ : Cardinal.{u_1}) [inst_5 : Fact κ.IsRegular] [∀ (j : J), CategoryTheory.IsCardinalPresentable (F.obj j) κ] [∀ (X : C), CategoryTheory.IsCardinalFiltered (CategoryTheory.CostructuredArrow F X) κ], (⊤.map F).IsCardinalFilteredGenerator κ :=
by sorry
