import Mathlib.CategoryTheory.FiberedCategory.Fiber
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring

set_option maxHeartbeats 400000
set_option autoImplicit false

universe u_1 u_2 u_3 u_4

theorem gym_calib_136 : ∀ {𝒮 : Type u_2} {𝒳 : Type u_4} [inst : CategoryTheory.Category.{u_1, u_2} 𝒮] [inst_1 : CategoryTheory.Category.{u_3, u_4} 𝒳] {p : CategoryTheory.Functor 𝒳 𝒮} {S : 𝒮} {a b : p.Fiber S} {φ ψ : a ⟶ b}, CategoryTheory.Functor.Fiber.fiberInclusion.map φ = CategoryTheory.Functor.Fiber.fiberInclusion.map ψ → φ = ψ :=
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

#print axioms gym_calib_136
