#!/usr/bin/env python3
"""Vol IV - experiment 4 (IVX-4): signed-int ordering of float32 bit patterns,
the comparison atomicMax((int*)&smem_max, __float_as_int(x)) performs in
csrc/fused_blackwell_bit_flash_decoding.cu. Pure Python struct, CPU only.
This tests the integer-ordering arithmetic, not the CUDA kernel."""
import json, struct
def as_int(x): return struct.unpack('<i', struct.pack('<f', x))[0]
init = -1e20
cases = {"all_negative": [-1.0, -2.0, -0.5], "mixed": [-1.0, 0.5, -2.0], "all_positive": [0.5, 1.0, 2.0]}
out = {"environment": "CPU-only, Python struct", "init_smem_max": init, "init_as_int": as_int(init), "cases": {}}
for name, vals in cases.items():
    m = as_int(init)
    for v in vals: m = max(m, as_int(v))   # what atomicMax over ints does
    picked = struct.unpack('<f', struct.pack('<i', m))[0]
    out["cases"][name] = {"scores": vals, "float_max": max(vals), "int_ordering_picks": picked, "agrees": picked == max(vals)}
print(json.dumps(out, indent=1))
