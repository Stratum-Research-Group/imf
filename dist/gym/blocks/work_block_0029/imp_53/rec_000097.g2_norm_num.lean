import Mathlib.LinearAlgebra.Multilinear.TensorProduct
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring

set_option maxHeartbeats 400000
set_option autoImplicit false

universe u_1 u_2 u_3 u_4 u_5 u_6

theorem gym_calib_097 : ∀ {R : Type u_1} {ι₁ : Type u_2} {ι₂ : Type u_3} [inst : CommSemiring R] {N₁ : Type u_4} [inst_1 : AddCommMonoid N₁] [inst_2 : Module R N₁] {N₂ : Type u_5} [inst_3 : AddCommMonoid N₂] [inst_4 : Module R N₂] {N : ι₁ ⊕ ι₂ → Type u_6} [inst_5 : (i : ι₁ ⊕ ι₂) → AddCommMonoid (N i)] [inst_6 : (i : ι₁ ⊕ ι₂) → Module R (N i)] (a : MultilinearMap R (fun i₁ => N (Sum.inl i₁)) N₁) (b : MultilinearMap R (fun i₂ => N (Sum.inr i₂)) N₂), MultilinearMap.domCoprodDep' (a ⊗ₜ[R] b) = a.domCoprodDep b :=
by norm_num
