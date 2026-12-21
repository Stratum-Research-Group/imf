import Mathlib

/-!
# Orthogonality of `±1` Eigenspaces Under an Isometric Involution

For a pairing `B : V → V → ℝ` satisfying `B x (-y) = -B x y` and an operator
`star : V → V` satisfying `B (star x) (star y) = B x y`, any `+1` eigenvector
(`star ω = ω`) and `-1` eigenvector (`star η = -η`) satisfy `B ω η = 0`. Also
records `(-1 : ℝ) ^ (2 * (4 - 2)) = 1` and its substitution into a square law.
-/

theorem even_power_sign_four_two : (-1 : ℝ) ^ (2 * (4 - 2)) = 1 := by
  norm_num

theorem even_sign_involution_square {V : Type*} [AddCommGroup V] [Module ℝ V]
    (star : V → V) (h_star : ∀ ω : V, star (star ω) = (-1 : ℝ) ^ (2 * (4 - 2)) • ω)
    (ω : V) : star (star ω) = ω := by
  rw [h_star, even_power_sign_four_two, one_smul]

theorem isometric_involution_eigenspace_orthogonal {V : Type*} [AddCommGroup V]
    (B : V → V → ℝ) (h_neg_right : ∀ x y, B x (-y) = - B x y)
    (star : V → V) (h_iso : ∀ x y, B (star x) (star y) = B x y)
    (ω η : V) (h_plus : star ω = ω) (h_minus : star η = - η) :
    B ω η = 0 := by
  have h1 : B (star ω) (star η) = B ω (-η) := by rw [h_plus, h_minus]
  have h2 : B (star ω) (star η) = B ω η := h_iso ω η
  rw [h2, h_neg_right] at h1
  linarith

#print axioms even_power_sign_four_two
#print axioms even_sign_involution_square
#print axioms isometric_involution_eigenspace_orthogonal
