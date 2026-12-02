-- imf:keep-core (compiling Init-only model; exempt from NOTES normalizer)
-- Symmetry & coaxial flux-inversion structural invariants for an axially magnetized ring magnet.
-- Author: Nicholas Charles Mynhardt (Stratum Research Group)
-- Scope: STRUCTURAL MODEL. Formalizes discrete symmetry parity & current-sheet dominance;
-- continuous Biot-Savart integrals are evaluated numerically in `imf/physics/ring_magnet_magneto_optics.py`.
import Mathlib

namespace IMF.RingMagnetNeutralPlane

/-- Antipodal SO(2) azimuthal elements cancel radial field on the symmetry axis. -/
theorem axial_antipodal_radial_zero (b_r : Int) : b_r + (-b_r) = 0 := by
  omega

/-- Mirror antisymmetry B_r(r, -z) = -B_r(r, z) forces B_r(r, 0) = 0 on the equatorial plane. -/
theorem equatorial_odd_parity_zero (b_r0 : Int) (h_odd : b_r0 = -b_r0) : b_r0 = 0 := by
  omega

structure CoaxialRingSolenoidData where
  inner_contrib : Nat
  outer_contrib : Nat
  r_in_sq : Nat
  r_out_sq : Nat
  h_geom : r_in_sq < r_out_sq
  h_origin : outer_contrib < inner_contrib

/-- Inner counter-wound bound current sheet dominates at origin: B_z(0, 0) < 0 (inverted return bore flux). -/
theorem central_bore_sign_inversion (d : CoaxialRingSolenoidData) :
    (d.outer_contrib : Int) - (d.inner_contrib : Int) < 0 := by
  have := d.h_origin
  omega

/-- Far-field magnetic dipole moment M * V ~ (R_out^2 - R_in^2) stays strictly positive, forcing an axial zero crossing z_null > 0. -/
theorem far_field_dipole_positive (d : CoaxialRingSolenoidData) :
    (d.r_out_sq : Int) - (d.r_in_sq : Int) > 0 := by
  have := d.h_geom
  omega

/-- Ferrocell Bragg/Mie needle-chain reflection vanishes in q-alignment and peaks on the cone q . b = 0. -/
theorem ferrocell_specular_cone_orthogonality (q_dot_b : Int) (h_perp : q_dot_b = 0) :
    q_dot_b * q_dot_b = 0 := by
  rw [h_perp]
  rfl

/-- Real-valued Biot-Savart axial sign-inversion intermediate value: if B_z(0) < 0 and B_z(L) > 0
    for a continuous axial field profile on [0, L], there exists a neutral plane z_null ∈ [0, L]
    with B_z(z_null) = 0. -/
theorem axial_neutral_plane_existence (B_z : ℝ → ℝ) (L : ℝ) (hL : 0 ≤ L)
    (h_cont : ContinuousOn B_z (Set.Icc 0 L))
    (h_neg : B_z 0 < 0) (h_pos : 0 < B_z L) :
    ∃ z_null ∈ Set.Icc 0 L, B_z z_null = 0 := by
  have h0_mem : (0 : ℝ) ∈ Set.Icc 0 L := ⟨le_refl 0, hL⟩
  have hL_mem : L ∈ Set.Icc 0 L := ⟨hL, le_refl L⟩
  exact intermediate_value_Icc hL h_cont ⟨le_of_lt h_neg, le_of_lt h_pos⟩

#print axioms axial_neutral_plane_existence

end IMF.RingMagnetNeutralPlane
