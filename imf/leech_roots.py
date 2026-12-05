"""
imf/leech_roots.py
Genuine Leech lattice (Lambda_24) minimal vectors, built from the extended binary Golay code.

Standard integer coordinates (lattice scaled by sqrt(8), so minimal norm^2 = 32):
  shape (+-2^8, 0^16)  : 759 octads x 2^7 sign patterns (even # of minus)     = 97,152
  shape (-+3, +-1^23)  : 24 positions x 4096 codewords                         = 98,304
  shape (+-4, +-4, 0^22): C(24,2) x 4                                          =  1,104
                                                                         total 196,560
Membership (is_leech_vector): x_i == m (mod 2) for all i; sum(x) == 4m (mod 8); and for each
residue k mod 4 the set {i : x_i == k (mod 4)} is a Golay codeword (m even: k = 2 only is
non-trivial; m odd: k = 1 and k = 3 sets are complementary codewords).
Divide by sqrt(8) for the usual norm^2 = 4 scaling.

Role: independent REFERENCE construction used by tests to validate the repo's canonical
generator (imf/leech_lattice.generate_leech24_minimal_roots, norm^2 8). The two use different
(Golay-equivalent) coordinate frames, so their vector sets differ, but both reproduce the exact
Leech kissing-configuration inner-product distribution. Production code uses the canonical one.
"""

from functools import lru_cache
from itertools import combinations

import torch


@lru_cache(maxsize=1)
def golay_codewords() -> torch.Tensor:
    """All 4096 codewords of the extended binary Golay code [24,12,8] as a uint8 [4096,24] tensor.

    Cyclic [23,12,7] code with g(x) = 1 + x^2 + x^4 + x^5 + x^6 + x^10 + x^11, extended by an
    overall parity bit.
    """
    g = [1, 0, 1, 0, 1, 1, 1, 0, 0, 0, 1, 1]  # coefficients of x^0..x^11
    rows = []
    for s in range(12):
        r = [0] * 23
        for i, c in enumerate(g):
            r[i + s] = c
        rows.append(r + [sum(r) % 2])
    gen = torch.tensor(rows, dtype=torch.uint8)                        # [12, 24]
    msgs = torch.arange(4096)
    bits = ((msgs[:, None] >> torch.arange(12)) & 1).to(torch.uint8)    # [4096, 12]
    return (bits.long() @ gen.long() % 2).to(torch.uint8)


@lru_cache(maxsize=1)
def leech_minimal_vectors_int() -> torch.Tensor:
    """All 196,560 minimal vectors as int8 [196560, 24] (norm^2 = 32)."""
    code = golay_codewords().long()
    out = []

    # (+-2^8, 0^16) on octads, even number of minus signs
    octads = code[code.sum(1) == 8]                                     # [759, 24]
    sign_bits = torch.arange(256)
    parity_ok = sign_bits[[bin(int(b)).count("1") % 2 == 0 for b in sign_bits]]  # 128 patterns
    signs8 = 1 - 2 * ((parity_ok[:, None] >> torch.arange(8)) & 1)      # [128, 8] in {+1,-1}
    for oc in octads:
        idx = oc.nonzero().squeeze(1)                                    # 8 positions
        v = torch.zeros(128, 24, dtype=torch.long)
        v[:, idx] = 2 * signs8
        out.append(v)

    # (-+3, +-1^23): v_i = (-1)^{c_i}, v_m = -3 * (-1)^{c_m}
    base = 1 - 2 * code                                                  # [4096, 24] in {+1,-1}
    for m in range(24):
        v = base.clone()
        v[:, m] = -3 * base[:, m]
        out.append(v)

    # (+-4, +-4, 0^22)
    for i, j in combinations(range(24), 2):
        for si in (4, -4):
            for sj in (4, -4):
                v = torch.zeros(1, 24, dtype=torch.long)
                v[0, i], v[0, j] = si, sj
                out.append(v)

    return torch.cat(out, dim=0).to(torch.int8)


@lru_cache(maxsize=1)
def golay_and_octad_bitmasks_u32() -> tuple[torch.Tensor, torch.Tensor]:
    """
    Returns `(golay_masks_u32 [4096], octad_masks_u32 [759])` as `int32` (reinterpret-safe as `uint32_t`
    since bits `0..23` are `< 2^24`) for `csrc/fused_blackwell_leech24_full_shell.cu`.
    """
    code = golay_codewords().to(torch.int64)  # [4096, 24]
    weights = (1 << torch.arange(24, dtype=torch.int64))
    golay_masks = (code * weights.unsqueeze(0)).sum(dim=1).to(torch.int32).contiguous()  # [4096]
    octad_rows = code[code.sum(dim=1) == 8]  # [759, 24]
    octad_masks = (octad_rows * weights.unsqueeze(0)).sum(dim=1).to(torch.int32).contiguous()  # [759]
    return golay_masks, octad_masks


def is_leech_vector(x: torch.Tensor) -> torch.Tensor:
    """Boolean mask: which rows of integer tensor [N,24] lie in the Leech lattice."""
    x = x.long()
    code_set = {tuple(r.tolist()) for r in golay_codewords()}
    ok = []
    for row in x:
        m = int(row[0].item()) % 2
        good = bool(((row % 2) == m).all()) and int(row.sum().item()) % 8 == (4 * m) % 8
        if good:
            r4 = row % 4
            sets = ([2] if m == 0 else [1, 3])
            for k in sets:
                if tuple((r4 == k).long().tolist()) not in code_set:
                    good = False
                    break
        ok.append(good)
    return torch.tensor(ok, dtype=torch.bool)
