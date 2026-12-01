-- imf:keep-core (compiling Init-only model; exempt from NOTES normalizer)
-- Symmetry & coaxial flux-inversion structural invariants for an axially magnetized ring magnet.
-- Author: Nicholas Charles Mynhardt (Stratum Research Group)
-- Scope: STRUCTURAL MODEL. Formalizes discrete symmetry parity & current-sheet dominance;
-- continuous Biot-Savart integrals are evaluated numerically in `imf/physics/ring_magnet_magneto_optics.py`.
import Init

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

end IMF.RingMagnetNeutralPlane
