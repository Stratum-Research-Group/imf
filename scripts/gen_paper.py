#!/usr/bin/env python3
"""Paper skeleton from a Lean file. Usage: gen_paper.py lean/X.lean "Title" NNNN"""
import sys, re, pathlib
lean, title, num = sys.argv[1], sys.argv[2], sys.argv[3]
src = pathlib.Path(lean).read_text(); thms = re.findall(r"theorem\s+(\w+)", src)
slug = re.sub(r"[^A-Z0-9]+", "_", title.upper()).strip("_")[:60]
out = pathlib.Path(f"papers/phase_6_blackwell_kernels_and_dma_engines/streams/STREAM_{num}_PAPER_{num}_{slug}.md")
out.write_text(f"""# Paper {num} — {title}

**Author:** Nicholas Charles Mynhardt (Stratum Research Group)

## Stage 1 — Empirical Paradox
TODO

## Stage 2 — Heuristic Hypotheses
TODO (at least two competing hypotheses)

## Stage 3 — Mathematical Deduction
TODO

## Stage 4 — Bottleneck Diagnosis
TODO (state what is measured vs extrapolated)

## Stage 5 — Verified Invariant
Lean module `{lean}`. Theorems: {', '.join(thms) or 'none'}.
**Scope:** state precisely what is and is not proved.
""")
print(out)
