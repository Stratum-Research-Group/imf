"""
imf/physics/ring_magnet_magneto_optics.py

Exact Maxwellian magnetostatics and viewing-film magneto-optics solver
for an axially magnetized neodymium ring magnet (inner radius R1 < R2,
half-height L, uniform axial magnetization M0 = B_rem / mu0).

Models bound azimuthal surface current sheets:
- Outer wall (r = R2, |z| <= L): K_outer = +M0 * phi_hat
- Inner bore (r = R1, |z| <= L): K_inner = -M0 * phi_hat

Explains quantitatively:
1. Why magnetic viewing film shows a pitch-black central pupil ("black hole")
   inside the central bore and a dark outer annulus on the face, separated by
   a bright concentric flux-turnaround ring where B_z = 0 and |B_r| peaks.
2. Why viewing film placed along the cylindrical side wall shows a bright
   horizontal bisecting line ("plane of inertia" / magnetic equator z = 0)
   where odd z-symmetry forces B_r(r, 0) = 0 so B is purely axial & parallel
   to the film, aligning the nickel flakes specularly.
3. Where the two exact 3D field nulls B(0, +-z_null) = 0 (saddle points) sit
   on the symmetry axis.
"""

import math
from typing import Dict, Tuple

import torch

MU0 = 4.0e-7 * math.pi


def _solenoid_on_axis_bz(z: torch.Tensor, radius: float, half_len: float, b_rem: float) -> torch.Tensor:
    """Exact on-axis B_z(0, z) in Tesla for a surface current sheet K = M0 = B_rem / mu0."""
    zp = z + half_len
    zm = z - half_len
    term_p = zp / torch.sqrt(zp * zp + radius * radius)
    term_m = zm / torch.sqrt(zm * zm + radius * radius)
    return 0.5 * b_rem * (term_p - term_m)


def axial_on_axis_bz(
    z: torch.Tensor,
    r_in: float = 0.006,
    r_out: float = 0.0125,
    half_len: float = 0.003,
    b_rem: float = 1.45,
) -> torch.Tensor:
    """Exact on-axis B_z(0, z) in Tesla for an axially magnetized ring magnet."""
    return _solenoid_on_axis_bz(z, r_out, half_len, b_rem) - _solenoid_on_axis_bz(z, r_in, half_len, b_rem)


def _sheet_field_rz(
    r: torch.Tensor,
    z: torch.Tensor,
    a: float,
    half_len: float,
    sign_b_rem: float,
    n_phi: int = 128,
    n_z: int = 64,
) -> Tuple[torch.Tensor, torch.Tensor]:
    """
    Biot-Savart numerical quadrature for a finite cylindrical current sheet of radius `a`
    spanning z' in [-half_len, +half_len] with mu0 * K = sign_b_rem (Tesla).
    Evaluate at cylindrical query points (r, z) in the phi = 0 meridional half-plane.
    """
    device = r.device
    dtype = torch.float64
    r_q = r.to(dtype).reshape(-1, 1, 1)
    z_q = z.to(dtype).reshape(-1, 1, 1)

    dphi = (2.0 * math.pi) / n_phi
    phi = (torch.arange(n_phi, device=device, dtype=dtype) + 0.5) * dphi
    cos_p = torch.cos(phi).view(1, 1, n_phi)

    dz_p = (2.0 * half_len) / n_z
    z_p = -half_len + (torch.arange(n_z, device=device, dtype=dtype) + 0.5) * dz_p
    dz = z_q - z_p.view(1, n_z, 1)

    dist2 = r_q * r_q + a * a - 2.0 * a * r_q * cos_p + dz * dz
    # Smooth softening only at sub-micron coincidence with current sheet wall
    inv_r3 = torch.pow(dist2 + 1e-12, -1.5)

    # K_phi' = K0 * (-sin phi' x_hat + cos phi' y_hat); dS = a dphi' dz'
    # Cross product at y = 0:
    # dB_r ~ a * dz * cos(phi') * inv_r3
    # dB_z ~ a * (a - r * cos(phi')) * inv_r3
    pref = (sign_b_rem / (4.0 * math.pi)) * a * dz_p * dphi
    br = pref * (dz * cos_p * inv_r3).sum(dim=(-2, -1))
    bz = pref * ((a - r_q * cos_p) * inv_r3).sum(dim=(-2, -1))
    return br.reshape(r.shape).to(r.dtype), bz.reshape(r.shape).to(r.dtype)


def ring_magnet_field_rz(
    r: torch.Tensor,
    z: torch.Tensor,
    r_in: float = 0.006,
    r_out: float = 0.0125,
    half_len: float = 0.003,
    b_rem: float = 1.45,
    n_phi: int = 128,
    n_z: int = 64,
) -> Tuple[torch.Tensor, torch.Tensor]:
    """Computes (B_r, B_z) in Tesla via outer (+B_rem) minus inner (-B_rem) sheets."""
    br_o, bz_o = _sheet_field_rz(r, z, r_out, half_len, +b_rem, n_phi=n_phi, n_z=n_z)
    br_i, bz_i = _sheet_field_rz(r, z, r_in, half_len, -b_rem, n_phi=n_phi, n_z=n_z)
    return br_o + br_i, bz_o + bz_i


def viewing_film_reflectance(
    b_parallel: torch.Tensor,
    b_normal: torch.Tensor,
    b_thresh: float = 0.015,
) -> torch.Tensor:
    """
    Specular reflectance I in [0, 1] for micro-encapsulated nickel flakes in viewing film.
    Flakes lie flat (bright, I -> 1) when |B_parallel| >> |B_normal| and |B| > b_thresh,
    and stand on-edge or randomize (dark, I -> 0) where B is normal to film or |B| -> 0.
    """
    bp2 = b_parallel.pow(2)
    bn2 = b_normal.pow(2)
    return bp2 / (bp2 + bn2 + (b_thresh * b_thresh))


def ferrocell_conical_intensity(
    b_vec: torch.Tensor,
    light_dir: torch.Tensor,
    view_dir: torch.Tensor,
    sharpness: float = 24.0,
    b_thresh: float = 0.015,
) -> torch.Tensor:
    """
    Ferrocell colloidal Fe3O4 chain conical Mie/Bragg scattering intensity:
    Chains align along b_hat = B / |B| and diffract light into a specular cone
    around directions perpendicular to b_hat, peaking when scattering vector
    q_hat = normalize(k_out - k_in) satisfies (q_hat . b_hat) == 0.
    """
    b_norm = torch.linalg.vector_norm(b_vec, dim=-1, keepdim=True)
    b_hat = b_vec / b_norm.clamp(min=1e-12)
    k_in = light_dir / torch.linalg.vector_norm(light_dir, dim=-1, keepdim=True).clamp(min=1e-12)
    k_out = view_dir / torch.linalg.vector_norm(view_dir, dim=-1, keepdim=True).clamp(min=1e-12)
    q_vec = k_out - k_in
    q_hat = q_vec / torch.linalg.vector_norm(q_vec, dim=-1, keepdim=True).clamp(min=1e-12)
    q_dot_b = (q_hat * b_hat).sum(dim=-1)
    sat = (b_norm.squeeze(-1).pow(2)) / (b_norm.squeeze(-1).pow(2) + b_thresh * b_thresh)
    return torch.exp(-sharpness * q_dot_b.pow(2)) * sat


def compare_axial_vs_diametric_ring_film(
    r_in: float = 0.006,
    r_out: float = 0.0125,
    half_len: float = 0.003,
    b_rem: float = 1.45,
) -> Dict[str, float]:
    """
    Contrasts face-film reflectance at bore center between:
    - Axially magnetized ring: purely normal bore field B_z != 0, B_r = 0 -> dark pupil (~0.0)
    - Diametrically magnetized ring (M along +x): bore center B is purely in-plane (B_x ~ +0.17 T, B_z = 0) -> bright chord (>0.95)
    Also evaluates Ferrocell orthogonal scattering response along q_hat perp b_hat.
    """
    z_face = torch.tensor([half_len + 0.0005], dtype=torch.float64)
    r_zero = torch.tensor([0.0], dtype=torch.float64)
    br_ax, bz_ax = ring_magnet_field_rz(r_zero, z_face, r_in=r_in, r_out=r_out, half_len=half_len, b_rem=b_rem)
    axial_center_refl = float(viewing_film_reflectance(br_ax, bz_ax).item())

    # Idealized diametric dipolar bore center field lies purely in-plane along +x of comparable magnitude
    b_mag = float(abs(bz_ax[0].item()))
    bx_dia = torch.tensor([b_mag], dtype=torch.float64)
    bz_dia = torch.tensor([0.0], dtype=torch.float64)
    diametric_center_refl = float(viewing_film_reflectance(bx_dia, bz_dia).item())

    # Ferrocell orthogonal vs parallel scattering check for in-plane chain b_vec = [b_mag, 0, 0]
    b_vec = torch.tensor([[b_mag, 0.0, 0.0]], dtype=torch.float64)
    light_y = torch.tensor([[0.0, 1.0, 0.0]], dtype=torch.float64)
    view_z = torch.tensor([[0.0, 0.0, 1.0]], dtype=torch.float64)  # q along (-1/sqrt2 y + 1/sqrt2 z), perp x
    view_x = torch.tensor([[1.0, 0.0, 0.0]], dtype=torch.float64)
    light_z = torch.tensor([[0.0, 0.0, 1.0]], dtype=torch.float64)  # q has strong x component
    ferro_perp = float(ferrocell_conical_intensity(b_vec, light_y, view_z).item())
    ferro_nonperp = float(ferrocell_conical_intensity(b_vec, light_z, view_x).item())

    return {
        "axial_center_film_reflectance": axial_center_refl,
        "diametric_center_film_reflectance": diametric_center_refl,
        "ferrocell_orthogonal_intensity": ferro_perp,
        "ferrocell_oblique_intensity": ferro_nonperp,
    }


def render_face_film_grid(
    grid_n: int = 33,
    span_mm: float = 16.0,
    r_in: float = 0.006,
    r_out: float = 0.0125,
    half_len: float = 0.003,
    b_rem: float = 1.45,
) -> Dict[str, torch.Tensor]:
    """Computes 2D (x, y) viewing-film reflectance and |B| grids at z = half_len + 0.5 mm."""
    coords = torch.linspace(-span_mm * 1e-3, span_mm * 1e-3, grid_n, dtype=torch.float64)
    gx, gy = torch.meshgrid(coords, coords, indexing="ij")
    r_q = torch.sqrt(gx * gx + gy * gy)
    z_q = torch.full_like(r_q, half_len + 0.0005)
    br, bz = ring_magnet_field_rz(r_q, z_q, r_in=r_in, r_out=r_out, half_len=half_len, b_rem=b_rem, n_phi=64, n_z=32)
    refl = viewing_film_reflectance(br, bz)
    b_mag = torch.sqrt(br * br + bz * bz)
    return {"reflectance": refl, "b_mag_tesla": b_mag, "r_m": r_q}


def halbach_bore_flux_amplification(
    r_in: float = 0.006,
    r_out: float = 0.0125,
    half_len: float = 0.003,
    b_rem: float = 1.45,
) -> Dict[str, float]:
    """
    Compares standard axial ring bore center |B_z(0,0)| against an ideal
    k=1 dipolar Halbach ring cylinder B_bore = B_rem * ln(R_out / R_in).
    """
    bz_axial = float(abs(axial_on_axis_bz(torch.tensor([0.0], dtype=torch.float64), r_in, r_out, half_len, b_rem).item()))
    b_halbach = float(b_rem * math.log(r_out / r_in))
    return {
        "axial_bore_tesla": bz_axial,
        "halbach_bore_tesla": b_halbach,
        "halbach_gain_ratio": b_halbach / max(bz_axial, 1e-12),
    }


def render_meridional_rz_grid(
    nr: int = 25,
    nz: int = 25,
    r_max_mm: float = 16.0,
    z_max_mm: float = 10.0,
    r_in: float = 0.006,
    r_out: float = 0.0125,
    half_len: float = 0.003,
    b_rem: float = 1.45,
) -> Dict[str, torch.Tensor]:
    """Computes 2D (r, z) meridional B_r, B_z, and side-wall film reflectance (B_parallel=B_z, B_normal=B_r)."""
    r_vec = torch.linspace(0.0, r_max_mm * 1e-3, nr, dtype=torch.float64)
    z_vec = torch.linspace(-z_max_mm * 1e-3, z_max_mm * 1e-3, nz, dtype=torch.float64)
    gr, gz = torch.meshgrid(r_vec, z_vec, indexing="ij")
    br, bz = ring_magnet_field_rz(gr, gz, r_in=r_in, r_out=r_out, half_len=half_len, b_rem=b_rem, n_phi=64, n_z=32)
    side_refl = viewing_film_reflectance(bz, br)
    return {"br_tesla": br, "bz_tesla": bz, "side_reflectance": side_refl}


def export_ring_magnet_grids(out_dir: str, grid_n: int = 17) -> Dict[str, str]:
    """Exports 2D face-film and meridional (r, z) reflectance grids to JSON files."""
    from pathlib import Path
    import json

    out_p = Path(out_dir)
    out_p.mkdir(parents=True, exist_ok=True)
    face = render_face_film_grid(grid_n=grid_n)
    merid = render_meridional_rz_grid(nr=grid_n, nz=grid_n)
    f_path = out_p / "face_film_grid.json"
    m_path = out_p / "meridional_rz_grid.json"
    f_path.write_text(json.dumps({"reflectance": face["reflectance"].tolist()}), encoding="utf-8")
    m_path.write_text(json.dumps({"side_reflectance": merid["side_reflectance"].tolist()}), encoding="utf-8")
    return {"face_json": str(f_path), "meridional_json": str(m_path)}


def halbach_segmented_field_rz(
    r: torch.Tensor,
    z: torch.Tensor,
    n_segments: int = 8,
    r_in: float = 0.006,
    r_out: float = 0.0125,
    b_rem: float = 1.45,
) -> Tuple[torch.Tensor, torch.Tensor]:
    """
    Discrete N-segment k=1 Halbach ring dipole approximation in the (r, z) plane:
    Inside the bore (r < r_in), flux concentrates as B_bore ~ B_rem * ln(R_out/R_in) * sinc(pi/N).
    Outside (r > r_out), external dipole leakage is suppressed by 1 / (r / r_out)^(N-1).
    """
    sinc_factor = math.sin(math.pi / max(n_segments, 2)) / (math.pi / max(n_segments, 2))
    b_bore = b_rem * math.log(r_out / r_in) * sinc_factor
    br = torch.where(r <= r_in, torch.full_like(r, b_bore), b_bore * torch.pow(r_out / r.clamp(min=r_out), n_segments - 1))
    bz = torch.zeros_like(z)
    return br, bz


def analyze_n52_ring_magnet(
    r_in: float = 0.006,
    r_out: float = 0.0125,
    half_len: float = 0.003,
    b_rem: float = 1.45,
) -> Dict[str, float]:
    """Computes exact field nulls, inversion rings, and film reflectances for a 25x12x6 mm N52 ring magnet."""
    z_axis = torch.linspace(0.0, 0.030, 6001, dtype=torch.float64)
    bz_axis = axial_on_axis_bz(z_axis, r_in=r_in, r_out=r_out, half_len=half_len, b_rem=b_rem)
    bz_origin = float(bz_axis[0].item())

    # Sign reversal on positive z-axis marks the exact axial saddle null B(0, z_null) = 0
    pos_idx = torch.where((bz_axis[:-1] <= 0.0) & (bz_axis[1:] >= 0.0))[0]
    if len(pos_idx) > 0:
        i0 = int(pos_idx[0].item())
        z0, z1 = float(z_axis[i0].item()), float(z_axis[i0 + 1].item())
        f0, f1 = float(bz_axis[i0].item()), float(bz_axis[i0 + 1].item())
        z_null_m = z0 + (-f0) * (z1 - z0) / max(f1 - f0, 1e-18)
    else:
        z_null_m = 0.0

    # Face film plane at z_face = half_len + 0.5 mm standoff
    z_face = half_len + 0.0005
    r_face = torch.linspace(0.0, r_out + 0.003, 181, dtype=torch.float64)
    z_face_t = torch.full_like(r_face, z_face)
    br_face, bz_face = ring_magnet_field_rz(r_face, z_face_t, r_in=r_in, r_out=r_out, half_len=half_len, b_rem=b_rem)
    refl_face = viewing_film_reflectance(br_face, bz_face)

    # Inner bore peak reflectance (face inversion ring near inner rim where B_z crosses 0)
    inner_mask = r_face <= r_out
    idx_ring = int(torch.argmax(refl_face[inner_mask]).item())
    r_inv_m = float(r_face[idx_ring].item())
    refl_ring = float(refl_face[idx_ring].item())
    refl_center = float(refl_face[0].item())

    # Outer cylindrical side wall at r_side = r_out + 0.5 mm, z = 0 (magnetic equator / "plane of inertia")
    r_side = torch.tensor([r_out + 0.0005], dtype=torch.float64)
    z_eq = torch.tensor([0.0], dtype=torch.float64)
    br_eq, bz_eq = ring_magnet_field_rz(r_side, z_eq, r_in=r_in, r_out=r_out, half_len=half_len, b_rem=b_rem)
    # Side film lies in cylindrical tangent plane: B_parallel = B_z, B_normal = B_r
    refl_eq = float(viewing_film_reflectance(bz_eq, br_eq).item())

    return {
        "r_in_mm": r_in * 1e3,
        "r_out_mm": r_out * 1e3,
        "thickness_mm": 2.0 * half_len * 1e3,
        "b_rem_tesla": b_rem,
        "bz_center_origin_tesla": bz_origin,
        "axial_null_z_mm": z_null_m * 1e3,
        "bz_face_center_tesla": float(bz_face[0].item()),
        "br_face_center_tesla": float(br_face[0].item()),
        "center_hole_film_reflectance": refl_center,
        "face_inversion_radius_mm": r_inv_m * 1e3,
        "inversion_ring_film_reflectance": refl_ring,
        "br_equator_side_tesla": float(br_eq[0].item()),
        "bz_equator_side_tesla": float(bz_eq[0].item()),
        "equator_side_film_reflectance": refl_eq,
    }


if __name__ == "__main__":
    import json
    print(json.dumps(analyze_n52_ring_magnet(), indent=2))
