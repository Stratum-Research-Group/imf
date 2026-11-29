#!/usr/bin/env python3
"""Append an epoch row to the milestones ledger (idempotent). Usage: update_ledger.py END_BLOCK "Domain" """
import sys, datetime
end, dom = int(sys.argv[1]), sys.argv[2]; p = "docs/CONSOLIDATED_STEPS_MILESTONES_LEDGER.md"
L = open(p).read().split("\n"); steps = f"{end*1_000_000:,}"
if any(steps in l and l.startswith("| **") for l in L): print("ledger row exists"); sys.exit(0)
idx = max(i for i, l in enumerate(L) if l.startswith("| **") and "Blocks" in l)
L.insert(idx+1, f"| **Epoch (auto)** | {steps} | Blocks {end-49}–{end} | {datetime.date.today()} | RTX 5060 Ti (SM 12.0) | {dom} |")
open(p, "w").write("\n".join(L)); print("ledger row added")
