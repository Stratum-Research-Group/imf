import Mathlib.CategoryTheory.Presentable.StrongGenerator
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring

set_option maxHeartbeats 400000
set_option autoImplicit false

universe u_1 u_2 u_3

theorem gym_calib_101 : ∀ {C : Type u_3} [inst : CategoryTheory.Category.{u_2, u_3} C] (P : CategoryTheory.ObjectProperty C) [CategoryTheory.ObjectProperty.EssentiallySmall.{u_1, u_2, u_3} P] (κ : Cardinal.{u_1}) [inst_2 : Fact κ.IsRegular] [P.ι.IsDense] [CategoryTheory.LocallySmall.{u_1, u_2, u_3} C], P ≤ CategoryTheory.isCardinalPresentable C κ → ∀ [∀ (X : C), CategoryTheory.IsCardinalFiltered (CategoryTheory.CostructuredArrow P.ι X) κ], P.IsCardinalFilteredGenerator κ :=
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

#print axioms gym_calib_101
