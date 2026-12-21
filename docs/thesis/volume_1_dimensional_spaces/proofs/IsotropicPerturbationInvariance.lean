import Mathlib

/-!
# Skew-Symmetric Bilinear Form Invariance Under Null-Orthogonal Perturbations

For a bilinear skew-symmetric pairing `B : SkewBilinearForm V`:
1. `isotropic_perturbation_invariance`: if `B.ω w₁ v = 0`, `B.ω u w₂ = 0`, and `B.ω w₁ w₂ = 0`,
   then `B.ω (u + w₁) (v + w₂) = B.ω u v`.
2. `skew_bilinear_alternating`: `B.ω u u = 0` for all `u : V`.
-/

variable {V : Type*} [AddCommGroup V] [Module ℝ V]

structure SkewBilinearForm (V : Type*) [AddCommGroup V] [Module ℝ V] where
  ω : V → V → ℝ
  add_left : ∀ x y z : V, ω (x + y) z = ω x z + ω y z
  add_right : ∀ x y z : V, ω x (y + z) = ω x y + ω x z
  smul_left : ∀ (c : ℝ) (x y : V), ω (c • x) y = c * ω x y
  smul_right : ∀ (c : ℝ) (x y : V), ω x (c • y) = c * ω x y
  skew : ∀ x y : V, ω x y = - ω y x

theorem isotropic_perturbation_invariance
    (B : SkewBilinearForm V)
    (u v w₁ w₂ : V)
    (h_w1_v : B.ω w₁ v = 0)
    (h_u_w2 : B.ω u w₂ = 0)
    (h_w1_w2 : B.ω w₁ w₂ = 0) :
    B.ω (u + w₁) (v + w₂) = B.ω u v := by
  rw [B.add_left]
  rw [B.add_right, B.add_right]
  rw [h_u_w2, h_w1_v, h_w1_w2]
  simp only [add_zero]

theorem skew_bilinear_alternating
    (B : SkewBilinearForm V)
    (u : V) :
    B.ω u u = 0 := by
  have h := B.skew u u
  linarith

#print axioms isotropic_perturbation_invariance
#print axioms skew_bilinear_alternating
