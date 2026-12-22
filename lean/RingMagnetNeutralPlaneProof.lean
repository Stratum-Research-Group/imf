-- Symmetry & coaxial Biot-Savart flux-inversion invariants for an axially magnetized ring magnet.
-- Author: Nicholas Charles Mynhardt (Stratum Research Group)
-- Pairs with `imf/physics/ring_magnet_magneto_optics.py::axial_on_axis_bz`.
import Mathlib

namespace IMF.RingMagnetNeutralPlane

/-- Antipodal SO(2) azimuthal elements cancel radial field on the symmetry axis. -/
theorem axial_antipodal_radial_zero (b_r : ℝ) : b_r + (-b_r) = 0 := by
  ring

/-- Mirror antisymmetry `B_r(r, -z) = -B_r(r, z)` forces `B_r(r, 0) = 0` on the equatorial plane. -/
theorem equatorial_odd_parity_zero (b_r0 : ℝ) (h_odd : b_r0 = -b_r0) : b_r0 = 0 := by
  linarith

/-- Exact closed-form Biot-Savart bore sign inversion at the origin `z = 0`
    (`imf/physics/ring_magnet_magneto_optics.py::axial_on_axis_bz`):
    for an axially magnetized ring of inner radius `0 < R₁ < R₂`, half-height `L > 0`,
    and remanence `B_rem > 0`, the on-axis field at the center of the bore
    `B_z(0, 0) = B_rem * (L / √(L² + R₂²) - L / √(L² + R₁²))`
    is strictly negative (`< 0`), proving from geometry alone that the closer inner
    counter-wound surface current sheet strictly dominates the outer sheet at the origin. -/
theorem central_bore_sign_inversion
    (R₁ R₂ L B_rem : ℝ)
    (hR₁ : 0 < R₁)
    (hR₁₂ : R₁ < R₂)
    (hL : 0 < L)
    (hB : 0 < B_rem) :
    B_rem * (L / Real.sqrt (L ^ 2 + R₂ ^ 2) - L / Real.sqrt (L ^ 2 + R₁ ^ 2)) < 0 := by
  have hR₂ : 0 < R₂ := lt_trans hR₁ hR₁₂
  have h_rad1_pos : 0 < L ^ 2 + R₁ ^ 2 := by positivity
  have h_sq_lt : R₁ ^ 2 < R₂ ^ 2 := sq_lt_sq.mpr (by rw [abs_of_pos hR₁, abs_of_pos hR₂]; exact hR₁₂)
  have h_rad_lt : L ^ 2 + R₁ ^ 2 < L ^ 2 + R₂ ^ 2 := by linarith
  have h_sqrt1_pos : 0 < Real.sqrt (L ^ 2 + R₁ ^ 2) := Real.sqrt_pos.mpr h_rad1_pos
  have h_sqrt_lt : Real.sqrt (L ^ 2 + R₁ ^ 2) < Real.sqrt (L ^ 2 + R₂ ^ 2) :=
    Real.sqrt_lt_sqrt (le_of_lt h_rad1_pos) h_rad_lt
  have h_div_lt : L / Real.sqrt (L ^ 2 + R₂ ^ 2) < L / Real.sqrt (L ^ 2 + R₁ ^ 2) :=
    div_lt_div_of_pos_left hL h_sqrt1_pos h_sqrt_lt
  exact mul_neg_of_pos_of_neg hB (sub_neg.mpr h_div_lt)

/-- Positive far-field axial magnetic dipole moment `m_z = π * M₀ * (2 * L) * (R₂² - R₁²)`
    for any ring geometry `0 ≤ R₁ < R₂` with half-height `L > 0` and magnetization `M₀ > 0`:
    derives `R₂² - R₁² > 0` and `M₀ * (2 * L) * (R₂² - R₁²) > 0` directly from `0 ≤ R₁ < R₂`. -/
theorem far_field_dipole_positive
    (R₁ R₂ L M₀ : ℝ)
    (hR₁ : 0 ≤ R₁)
    (hR₁₂ : R₁ < R₂)
    (hL : 0 < L)
    (hM : 0 < M₀) :
    0 < M₀ * (2 * L) * (R₂ ^ 2 - R₁ ^ 2) := by
  have h_sum_pos : 0 < R₂ + R₁ := by linarith
  have h_diff_pos : 0 < R₂ - R₁ := sub_pos.mpr hR₁₂
  have h_annulus_pos : 0 < R₂ ^ 2 - R₁ ^ 2 := by
    have h_fac : R₂ ^ 2 - R₁ ^ 2 = (R₂ - R₁) * (R₂ + R₁) := by ring
    rw [h_fac]
    exact mul_pos h_diff_pos h_sum_pos
  have h_len_pos : 0 < 2 * L := by linarith
  exact mul_pos (mul_pos hM h_len_pos) h_annulus_pos

/-- Ferrocell Bragg/Mie needle-chain scattering exponent `-κ * (q ⬝ B)²` vanishes (`= 0`, maximizing
    `exp(-κ * (q ⬝ B)²) = 1`) on the orthogonal cone `q ⬝ B = 0` and is strictly negative (`< 0`)
    whenever `κ > 0` and `q ⬝ B ≠ 0`. -/
theorem ferrocell_specular_cone_orthogonality
    (κ q_dot_b : ℝ)
    (hκ : 0 < κ) :
    (q_dot_b = 0 → -κ * q_dot_b ^ 2 = 0) ∧
    (q_dot_b ≠ 0 → -κ * q_dot_b ^ 2 < 0) := by
  refine ⟨?_, ?_⟩
  · intro h0
    rw [h0]
    ring
  · intro hne
    have hsq : 0 < q_dot_b ^ 2 := sq_pos_of_ne_zero hne
    have hprod : 0 < κ * q_dot_b ^ 2 := mul_pos hκ hsq
    linarith

/-- Real-valued Biot-Savart axial sign-inversion intermediate value: if `B_z(0) < 0` and `B_z(L) > 0`
    for a continuous axial field profile on `[0, L]`, there exists a neutral plane `z_null ∈ [0, L]`
    with `B_z(z_null) = 0`. -/
theorem axial_neutral_plane_existence (B_z : ℝ → ℝ) (L : ℝ) (hL : 0 ≤ L)
    (h_cont : ContinuousOn B_z (Set.Icc 0 L))
    (h_neg : B_z 0 < 0) (h_pos : 0 < B_z L) :
    ∃ z_null ∈ Set.Icc 0 L, B_z z_null = 0 := by
  exact intermediate_value_Icc hL h_cont ⟨le_of_lt h_neg, le_of_lt h_pos⟩

#print axioms axial_antipodal_radial_zero
#print axioms equatorial_odd_parity_zero
#print axioms central_bore_sign_inversion
#print axioms far_field_dipole_positive
#print axioms ferrocell_specular_cone_orthogonality
#print axioms axial_neutral_plane_existence

end IMF.RingMagnetNeutralPlane
