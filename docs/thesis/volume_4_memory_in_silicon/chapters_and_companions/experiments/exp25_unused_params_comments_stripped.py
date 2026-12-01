#!/usr/bin/env python3
"""Vol IV - run record IVX-25: unused-parameter census for __global__ kernels in csrc/*.cu.
Static text analysis. For each __global__ function, parameters are parsed from the signature and a
parameter counts as 'unused' if its name does not occur again in the function body (brace-matched).
Revision of IVX-6: // and /* */ comments are removed before parsing (IVX-6 left them in, so an unbalanced parenthesis inside a comment in one signature hid a kernel, and names in comments counted as uses). Limits: strings are not stripped, macros and helper calls are not followed."""
import glob, json, os, re, sys
d = sys.argv[1] if len(sys.argv) > 1 else "/downloads/imf/csrc"
pat = sys.argv[2] if len(sys.argv) > 2 else "*.cu"
rows = []
for f in sorted(glob.glob(os.path.join(d, pat))):
    t = re.sub(r"/\*.*?\*/|//[^\n]*", lambda m: " " * 0 if False else re.sub(r"[^\n]", " ", m.group(0)), open(f, errors="replace").read(), flags=re.S)
    for m in re.finditer(r"__global__[^(;{]*?\b(\w+)\s*\(", t):
        name = m.group(1); i = m.end(); depth = 1
        while i < len(t) and depth:
            depth += (t[i] == "("); depth -= (t[i] == ")"); i += 1
        sig = t[m.end():i-1]
        j = t.find("{", i)
        if j < 0 or t[i:j].strip(): continue   # declaration only
        k = j; depth = 0
        while k < len(t):
            depth += (t[k] == "{"); depth -= (t[k] == "}"); k += 1
            if depth == 0: break
        body = t[j:k]
        sig = re.sub(r"//[^\n]*", "", sig)
        params = []
        for p in sig.split(","):
            mm = re.search(r"(\w+)\s*(?:\[[^\]]*\])?\s*$", p.strip())
            if mm: params.append(mm.group(1))
        unused = [p for p in params if not re.search(r"\b%s\b" % re.escape(p), body)]
        rows.append({"file": os.path.basename(f), "kernel": name, "params": len(params), "unused": unused})
out = {"pattern": pat, "kernels": len(rows),
       "kernels_with_unused_param": sum(bool(r["unused"]) for r in rows),
       "total_unused_params": sum(len(r["unused"]) for r in rows),
       "rows": [r for r in rows if r["unused"]]}
print(json.dumps(out, indent=1))
