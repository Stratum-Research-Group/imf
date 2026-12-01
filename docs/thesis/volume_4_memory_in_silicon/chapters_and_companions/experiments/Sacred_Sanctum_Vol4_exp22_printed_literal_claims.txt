#!/usr/bin/env python3
"""Vol IV - run record IVX-22: static census of print() lines under scripts/ and benchmarks/ (IMF d35ba310) whose text contains a
result-like phrase and no interpolation or variable. Phrases: 100.0%, 100%, Zero , Stable, PASSED, Verified, SUCCESS, Exact.
A print counts as 'literal' if its argument contains no '{' and no '%s'/'%d'/'%.' and no '+' or ',' joining a variable.
Presence is triage; a literal line may follow a real assertion. Static text search only."""
import glob, json, os, re, sys
root = sys.argv[1] if len(sys.argv) > 1 else "/downloads/imf"
files = [f for sub in ("scripts", "benchmarks") for f in glob.glob(os.path.join(root, sub, "**", "*.py"), recursive=True)]
PH = re.compile(r"100\.0%|100%|\bZero\b|\bStable\b|PASSED|\bVerified\b|SUCCESS|\bExact\b")
hits = []; per_file = {}
for f in files:
    L = open(f, errors="replace").read().splitlines()
    for i, l in enumerate(L, 1):
        m = re.match(r"\s*print\(\s*f?([\"'])(.*)\1\s*\)\s*$", l)
        if not m: continue
        s = m.group(2)
        if PH.search(s) and "{" not in s and "%s" not in s and "%d" not in s:
            hits.append((os.path.relpath(f, root), i)); per_file[os.path.relpath(f, root)] = per_file.get(os.path.relpath(f, root), 0) + 1
r = {"py_files": len(files), "literal_result_phrase_prints": len(hits), "files_with_one_or_more": len(per_file),
     "top_files": sorted(per_file.items(), key=lambda kv: -kv[1])[:10], "first_20_locations": [f"{a}:{b}" for a, b in hits[:20]]}
print(json.dumps(r, indent=1)); json.dump(r, open("exp22_printed_literal_claims.result.json", "w"), indent=1)
