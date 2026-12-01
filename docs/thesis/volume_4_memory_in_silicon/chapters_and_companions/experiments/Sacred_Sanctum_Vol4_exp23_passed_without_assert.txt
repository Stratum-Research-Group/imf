#!/usr/bin/env python3
"""Vol IV - run record IVX-23: for scripts/verify_vol1_worked_examples.py and scripts/verify_vol2_worked_examples.py (IMF d35ba310),
for each print() containing 'PASSED', report whether any assert / isclose / allclose / raise / if-test appears between the preceding
banner( or PASSED print and this print. 'Static' reading of text only; a worked example may be checked by a function called in that span,
which this test does not see (method limit): spans with only a call are reported separately."""
import json, os, re, sys
root = sys.argv[1] if len(sys.argv) > 1 else "/downloads/imf"
out = {}
for name in ("verify_vol1_worked_examples.py", "verify_vol2_worked_examples.py"):
    L = open(os.path.join(root, "scripts", name), errors="replace").read().splitlines()
    prev = 0; rows = []
    for i, l in enumerate(L, 1):
        if re.search(r"\bbanner\(", l) and "def banner" not in l: prev = i
        if re.match(r"\s*print\(f?[\"'][^\"']*EX [0-9.]+: PASSED", l):
            span = "\n".join(L[prev:i-1])
            asserted = bool(re.search(r"\bassert\b|isclose|allclose|\braise\b|\bif\b", span))
            called = bool(re.search(r"\w+\(", span))
            rows.append({"line": i, "assert_like_in_span": asserted, "any_call_in_span": called, "span_lines": i - 1 - prev})
            prev = i
    out[name] = {"PASSED_prints": len(rows), "with_assert_like": sum(r["assert_like_in_span"] for r in rows),
                 "without_assert_like": [r["line"] for r in rows if not r["assert_like_in_span"]],
                 "without_assert_and_no_call": [r["line"] for r in rows if not r["assert_like_in_span"] and not r["any_call_in_span"]]}
print(json.dumps(out, indent=1)); json.dump(out, open("exp23_passed_without_assert.result.json", "w"), indent=1)
