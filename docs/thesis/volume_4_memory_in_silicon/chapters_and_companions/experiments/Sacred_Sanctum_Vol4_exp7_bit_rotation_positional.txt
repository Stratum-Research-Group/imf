#!/usr/bin/env python3
"""Vol IV - run record IVX-7: positional behavior of the bit-rotation 'RoPE' in
csrc/fused_blackwell_bit_rope_attention.cu (lines 47-50): hamming = popcount(rotl(q,i%32) ^ rotl(k,j%32)).
CPU-only Python port of that arithmetic on random 32-bit words. Tests the arithmetic, not the CUDA kernel."""
import json, random
M = 0xFFFFFFFF
def rotl(x, n):
    n %= 32
    return ((x << n) | (x >> ((32 - n) % 32))) & M
pc = lambda x: bin(x).count("1")
random.seed(7)
trials = 20000
rel_ok = 0; shift_ok = 0; alias = 0
for _ in range(trials):
    q, k = random.getrandbits(32), random.getrandbits(32)
    i, j = random.randrange(4096), random.randrange(4096)
    s = pc(rotl(q, i) ^ rotl(k, j))
    # relative form: popcount(q ^ rotl(k, j - i))
    rel_ok += (s == pc(q ^ rotl(k, (j - i) % 32)))
    # same relative offset, both positions shifted by an arbitrary t
    t = random.randrange(4096)
    shift_ok += (s == pc(rotl(q, i + t) ^ rotl(k, j + t)))
    # aliasing: positions 32 apart give identical scores
    alias += (s == pc(rotl(q, i) ^ rotl(k, j + 32)))
out = {"environment": "CPU-only, Python", "seed": 7, "trials": trials,
       "score_equals_popcount_q_xor_rot_k_by_(j-i)": rel_ok,
       "score_unchanged_when_both_positions_shift": shift_ok,
       "score_unchanged_when_j_moves_by_32": alias}
print(json.dumps(out, indent=1))
