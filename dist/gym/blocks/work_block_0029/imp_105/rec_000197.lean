import Mathlib.CategoryTheory.Sites.PreservesLocallyBijective
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring

set_option maxHeartbeats 400000
set_option autoImplicit false

universe u_1 u_2 u_3 u_4 u_5 u_6 u_7 u_8

theorem gym_calib_197 : ∀ {C : Type u_2} {D : Type u_4} {A : Type u_6} [inst : CategoryTheory.Category.{u_1, u_2} C] [inst_1 : CategoryTheory.Category.{u_3, u_4} D] [inst_2 : CategoryTheory.Category.{u_5, u_6} A] (J : CategoryTheory.GrothendieckTopology C) (K : CategoryTheory.GrothendieckTopology D) (H : CategoryTheory.Functor C D) {F G : CategoryTheory.Functor Dᵒᵖ A} (f : F ⟶ G) {FA : A → A → Type u_7} {CA : A → Type u_8} [inst_3 : (X Y : A) → FunLike (FA X Y) (CA X) (CA Y)] [inst_4 : CategoryTheory.ConcreteCategory A FA], CategoryTheory.CoverPreserving J K H → ∀ [H.IsCoverDense K] [CategoryTheory.Presheaf.IsLocallyInjective J (H.op.whiskerLeft f)], CategoryTheory.Presheaf.IsLocallyInjective K f :=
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

#print axioms gym_calib_197
