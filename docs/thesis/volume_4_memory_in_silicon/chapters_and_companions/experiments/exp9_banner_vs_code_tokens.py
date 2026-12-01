#!/usr/bin/env python3
"""Vol IV - run record IVX-9: banner-vs-code token check over csrc/*.cu (static text analysis; nothing compiled).
Banner = the leading comment text (the first block comment or the run of // lines at file start; skipping #include lines
is not needed because only comment text is taken). Code = file text with all comments removed.
Each claim phrase in the banner is paired with a code token whose presence the claim implies.
Limits: a phrase may be used loosely; a token may live in a header the file includes; absence is 'not found in the file'."""
import glob, json, os, re, sys
d = sys.argv[1] if len(sys.argv) > 1 else "/downloads/imf/csrc"
pat = sys.argv[2] if len(sys.argv) > 2 else "*.cu"
CLAIMS = {  # claim name: (banner regex, code regex that should exist)
 "shared memory": (r"shared[- ]memory|smem|shared tile", r"__shared__|extern\s+__shared__"),
 "warp-level": (r"warp[- ]level|warp shuffle|warp register|in warp", r"__shfl|__syncwarp|__ballot|__activemask"),
 "popcount": (r"popcount|hamming", r"__popc|__popcll|popcount"),
 "tensor core / MMA": (r"tensor core|\bmma\b|wgmma|tcgen05", r"\bmma\.|wmma|wgmma|tcgen05|mma_sync|nvcuda::wmma"),
 "async copy / TMA": (r"cp\.async|\bTMA\b|tensor memory accelerator", r"cp\.async|cp_async|cuda::memcpy_async|__pipeline|cp\.reduce\.async|tma"),
 "atomics": (r"atomic", r"atomic[A-Z]\w*\(|atomic_"),
}
def strip(t):
    return re.sub(r"//[^\n]*|/\*.*?\*/", "", t, flags=re.S)
def banner(t):
    m = re.match(r"\s*(/\*.*?\*/)", t, re.S)
    if m: return m.group(1)
    lines = []
    for ln in t.splitlines():
        s = ln.strip()
        if s.startswith("//"): lines.append(s)
        elif s.startswith("#") or not s: 
            if lines: break
            continue
        else: break
    return "\n".join(lines)
rows = []; tot = {k: [0, 0] for k in CLAIMS}  # [claimed, claimed_but_absent]
files = sorted(glob.glob(os.path.join(d, pat)))
for f in files:
    t = open(f, errors="replace").read()
    b, c = banner(t), strip(t)
    miss = []
    for k, (bp, cp) in CLAIMS.items():
        if re.search(bp, b, re.I):
            tot[k][0] += 1
            if not re.search(cp, c, re.I if k == "async copy / TMA" else 0):
                tot[k][1] += 1; miss.append(k)
    if miss: rows.append({"file": os.path.basename(f), "claimed_but_not_found": miss})
out = {"pattern": pat, "files": len(files),
       "files_with_a_claim_not_found": len(rows),
       "by_claim": {k: {"files_claiming": v[0], "claimed_not_found_in_code": v[1]} for k, v in tot.items()},
       "rows": rows}
print(json.dumps(out, indent=1))
