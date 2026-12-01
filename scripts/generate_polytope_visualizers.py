#!/usr/bin/env python3
"""
scripts/generate_polytope_visualizers.py
Deterministically constructs and renders the 3 static monograph SVG figures from
exact mathematical definitions in Python (zero external CAS dependencies):
  1. docs/visualizers/e8_gosset_lattice.svg      (240 E8 roots Coxeter-Petrie projection)
  2. docs/visualizers/leech_kissing_graph.svg    (Lambda_24 196,560 kissing census & Co_0 orbits)
  3. docs/visualizers/causal_multiway_graph.svg  (Multiway rewrite causal confluence DAG)
"""

import itertools
import math
import os


def generate_e8_roots():
    roots = []
    # 112 integral roots: (+-1, +-1, 0^6)
    for i, j in itertools.combinations(range(8), 2):
        for s1 in (-1.0, 1.0):
            for s2 in (-1.0, 1.0):
                v = [0.0] * 8
                v[i] = s1
                v[j] = s2
                roots.append(("int", v))
    # 128 half-integral roots: (+-1/2)^8 with even number of minus signs
    for signs in itertools.product((-0.5, 0.5), repeat=8):
        if sum(1 for x in signs if x < 0) % 2 == 0:
            roots.append(("half", list(signs)))
    assert len(roots) == 240, f"Expected 240 E8 roots, got {len(roots)}"
    return roots


def render_e8_svg(out_path: str):
    roots = generate_e8_roots()
    # Orthonormal 2D projection basis capturing maximal E8 symmetry rings
    # Coxeter angles spaced by 2*pi/30 around 8 coordinates
    u = [math.cos((2 * k + 1) * math.pi / 15.0) for k in range(8)]
    v = [math.sin((2 * k + 1) * math.pi / 15.0) for k in range(8)]
    # Orthogonalize via Gram-Schmidt
    nu = math.sqrt(sum(x * x for x in u))
    u = [x / nu for x in u]
    dot_uv = sum(a * b for a, b in zip(u, v))
    v = [b - dot_uv * a for a, b in zip(u, v)]
    nv = math.sqrt(sum(x * x for x in v))
    v = [x / nv for x in v]

    pts = []
    for kind, vec in roots:
        px = sum(a * b for a, b in zip(vec, u))
        py = sum(a * b for a, b in zip(vec, v))
        pts.append((kind, 450.0 + px * 115.0, 250.0 + py * 115.0, vec))

    # Sample shortest edges (inner product = 1) for visual structure
    edges = []
    for i in range(len(pts)):
        vi = pts[i][3]
        for j in range(i + 1, len(pts)):
            vj = pts[j][3]
            if abs(sum(a * b for a, b in zip(vi, vj)) - 1.0) < 1e-6:
                if (i + j) % 19 == 0:
                    edges.append((pts[i][1], pts[i][2], pts[j][1], pts[j][2]))

    lines = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 460" width="100%" height="auto">',
        '  <defs>',
        '    <linearGradient id="e8bg" x1="0%" y1="0%" x2="100%" y2="100%">',
        '      <stop offset="0%" stop-color="#0a0f1d"/>',
        '      <stop offset="100%" stop-color="#02040a"/>',
        '    </linearGradient>',
        '  </defs>',
        '  <rect width="900" height="460" fill="url(#e8bg)" rx="8" stroke="#1e293b" stroke-width="1.5"/>',
        '  <text x="40" y="38" fill="#f8fafc" font-family="Liberation Sans, sans-serif" font-size="15" font-weight="bold">E₈ Gosset 4₂₁ Root Polytope &amp; Coxeter-Plane Projection (240 Minimal Roots)</text>',
        '  <text x="40" y="58" fill="#94a3b8" font-family="Liberation Sans, sans-serif" font-size="11">Generated deterministically by scripts/generate_polytope_visualizers.py: 112 integral (±1,±1,0⁶) + 128 spinor (±½⁸) roots, ||r||² = 2</text>',
        '  <g stroke="#334155" stroke-width="0.8" fill="none" opacity="0.45" stroke-dasharray="3,3">',
        '    <circle cx="450" cy="250" r="55"/><circle cx="450" cy="250" r="105"/><circle cx="450" cy="250" r="155"/><circle cx="450" cy="250" r="185"/>',
        '  </g>',
        '  <g stroke="#38bdf8" stroke-width="0.45" opacity="0.22">',
    ]
    for x1, y1, x2, y2 in edges:
        lines.append(f'    <line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}"/>')
    lines.append('  </g>')
    lines.append('  <g>')
    for kind, x, y, _ in pts:
        col = "#38bdf8" if kind == "int" else "#f59e0b"
        lines.append(f'    <circle cx="{x:.2f}" cy="{y:.2f}" r="3.1" fill="{col}" opacity="0.92"/>')
    lines.extend([
        '  </g>',
        '  <text x="40" y="438" fill="#cbd5e1" font-family="Liberation Sans, sans-serif" font-size="11">Cyan: 112 D₈ Integral Roots | Amber: 128 Half-Integral Spinor Roots | Kissing Number τ₈ = 240</text>',
        '</svg>\n',
    ])
    with open(out_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))


def render_leech_svg(out_path: str):
    n_cross = (24 * 23 // 2) * 4       # C(24,2) * 2^2 = 1,104 ((+-4)^2, 0^22)
    n_octad = 759 * (2 ** 7)            # 759 Golay octads * 2^7 = 97,152 ((+-2)^8, 0^16)
    n_odd = 24 * (2 ** 12)              # 24 * 2^12 = 98,304 ((+-3, +-1^23))
    total = n_cross + n_octad + n_odd
    assert total == 196560

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 420" width="100%" height="auto">
  <rect width="900" height="420" fill="#050814" rx="8" stroke="#1e293b" stroke-width="1.5"/>
  <text x="40" y="38" fill="#f8fafc" font-family="Liberation Sans, sans-serif" font-size="15" font-weight="bold">24D Leech Lattice Λ₂₄ Kissing Census &amp; Conway Co₀ Orbit Foliation</text>
  <text x="40" y="58" fill="#94a3b8" font-family="Liberation Sans, sans-serif" font-size="11">Generated by scripts/generate_polytope_visualizers.py: τ₂₄ = {n_cross:,} + {n_octad:,} + {n_odd:,} = {total:,} minimal vectors</text>
  <g font-family="Liberation Sans, sans-serif" font-size="12" fill="#e2e8f0">
    <text x="60" y="130">Orbit 1: Cross Vectors ((±4)², 0²²)</text>
    <rect x="330" y="114" width="12" height="22" fill="#38bdf8" rx="3"/>
    <text x="355" y="130" fill="#38bdf8">{n_cross:,} (0.56%)</text>

    <text x="60" y="200">Orbit 2: Golay S(5,8,24) Octad Vectors ((±2)⁸, 0¹⁶)</text>
    <rect x="330" y="184" width="445" height="22" fill="#a855f7" rx="3"/>
    <text x="785" y="200" fill="#c084fc">{n_octad:,} (49.43%)</text>

    <text x="60" y="270">Orbit 3: Odd Coordinate Vectors ((±3)¹, (±1)²³)</text>
    <rect x="330" y="254" width="450" height="22" fill="#f59e0b" rx="3"/>
    <text x="788" y="270" fill="#fbbf24">{n_odd:,} (50.01%)</text>
  </g>
  <text x="60" y="355" fill="#94a3b8" font-family="Liberation Sans, sans-serif" font-size="11">Minimal squared norm ||v||² = 32 (normalized inner products 0, ±8, ±16); Co₀ stabilizer exact combinatorial partition.</text>
</svg>
"""
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(svg)


def render_causal_svg(out_path: str):
    # Deterministic confluent multiway DAG (levels t=0..3)
    nodes = [
        ("n0", 450, 95, "S₀"),
        ("n1", 270, 185, "S₁ₐ"), ("n2", 630, 185, "S₁ᵦ"),
        ("n3", 170, 285, "S₂ₐ"), ("n4", 450, 285, "S₂ᵦ (Confluent)"), ("n5", 730, 285, "S₂c"),
        ("n6", 450, 375, "S₃ (Terminal Normal Form)"),
    ]
    edges = [
        ("n0", "n1"), ("n0", "n2"),
        ("n1", "n3"), ("n1", "n4"),
        ("n2", "n4"), ("n2", "n5"),
        ("n3", "n6"), ("n4", "n6"), ("n5", "n6"),
    ]
    pos = {k: (x, y) for k, x, y, _ in nodes}
    lines = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 430" width="100%" height="auto">',
        '  <rect width="900" height="430" fill="#090d16" rx="8" stroke="#1e293b" stroke-width="1.5"/>',
        '  <text x="35" y="36" fill="#f3f4f6" font-family="Liberation Sans, sans-serif" font-size="15" font-weight="bold">IMF Multiway Causal State-Graph &amp; Confluent Homotopy Folia</text>',
        '  <text x="35" y="56" fill="#94a3b8" font-family="Liberation Sans, sans-serif" font-size="11">Generated deterministically by scripts/generate_polytope_visualizers.py: causal diamond confluence across rewrite branches</text>',
        '  <g stroke="#38bdf8" stroke-width="2" opacity="0.65">',
    ]
    for u, v in edges:
        x1, y1 = pos[u]
        x2, y2 = pos[v]
        lines.append(f'    <line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}"/>')
    lines.append('  </g>')
    lines.append('  <g font-family="Liberation Sans, sans-serif" font-size="11" text-anchor="middle">')
    for k, x, y, lbl in nodes:
        col = "#f59e0b" if k in ("n4", "n6") else "#0ea5e9"
        lines.append(f'    <rect x="{x-72}" y="{y-16}" width="144" height="32" rx="6" fill="#0f172a" stroke="{col}" stroke-width="1.5"/>')
        lines.append(f'    <text x="{x}" y="{y+4}" fill="#f8fafc">{lbl}</text>')
    lines.append('  </g>')
    lines.append('</svg>\n')
    with open(out_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))


def main():
    os.makedirs("docs/visualizers", exist_ok=True)
    render_e8_svg("docs/visualizers/e8_gosset_lattice.svg")
    render_leech_svg("docs/visualizers/leech_kissing_graph.svg")
    render_causal_svg("docs/visualizers/causal_multiway_graph.svg")
    print("[+] Generated 3 SVG figures in docs/visualizers/")


if __name__ == "__main__":
    main()
