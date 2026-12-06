#!/usr/bin/env python3
"""
scripts/imf_sovereign_agent_cli.py

Sovereign Closed-Loop Agent CLI (`IMFNextGenPolytopeLM` + Speculative Drafter + Lean 4 + PAL + DUNE + FWSP)
===========================================================================================================
Examples:
  uv run python scripts/imf_sovereign_agent_cli.py \
      --task "Prove theorem add_zero_right_demo (n : ℕ) : n + 0 = n" --json

  uv run python scripts/imf_sovereign_agent_cli.py \
      --task "Solve: Janet has 9 eggs and buys 15 more, then bakes 3 cakes using 4 eggs each. What is 9 + 15 - 3 * 4?" --json
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import torch

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from imf.code_bpe_tokenizer import CodeBPETokenizer
from imf.cognitive_state_store import CognitiveStateStore
from imf.nextgen_polytope_lm import IMFNextGenPolytopeLM
from imf.sovereign_closed_loop_agent import SovereignClosedLoopAgent


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="IMF Sovereign Closed-Loop Reasoning & Consolidation CLI")
    p.add_argument(
        "--checkpoint",
        type=str,
        default="checkpoints/imf_nextgen_clutch_768d_wave8_mixed_e8.imf",
        help="Path to `.imf` model checkpoint (BF16, Mixed-E8, or Two-Shell Leech24).",
    )
    p.add_argument(
        "--drafter",
        type=str,
        default="",
        help="Optional `.imf` drafter checkpoint for exact lossless speculative decoding.",
    )
    p.add_argument(
        "--tokenizer",
        type=str,
        default="checkpoints/hybrid_bpe_tokenizer_4k.json",
        help="Path to CodeBPETokenizer JSON.",
    )
    p.add_argument(
        "--dune-db",
        type=str,
        default="checkpoints/sovereign_agent_dune.db",
        help="SQLite path for DUNE provenance DAG.",
    )
    p.add_argument(
        "--task",
        action="append",
        default=[],
        help="Directive(s) to execute sequentially (repeatable). Launches REPL if omitted.",
    )
    p.add_argument("--no-consolidate", action="store_true", help="Disable ContinualFWSP readout consolidation.")
    p.add_argument("--pure-neural", action="store_true", help="Disable Mathlib portfolio tactics in Lean 4 mode.")
    p.add_argument("--device", type=str, default="cuda" if torch.cuda.is_available() else "cpu")
    p.add_argument("--json", action="store_true", help="Emit structured JSON output.")
    return p


def main() -> int:
    args = build_parser().parse_args()
    tok = CodeBPETokenizer.load(args.tokenizer)
    model = IMFNextGenPolytopeLM.from_imf_checkpoint(args.checkpoint, device=args.device)
    drafter = (
        IMFNextGenPolytopeLM.from_imf_checkpoint(args.drafter, device=args.device)
        if args.drafter and Path(args.drafter).exists()
        else None
    )
    store = CognitiveStateStore(db_path=args.dune_db)
    agent = SovereignClosedLoopAgent(
        model=model,
        tokenizer=tok,
        device=args.device,
        dune_store=store,
        drafter=drafter,
    )

    if args.task:
        outputs = []
        for t_str in args.task:
            res = agent.execute(
                t_str,
                consolidate=not args.no_consolidate,
                include_portfolio=not args.pure_neural,
            )
            outputs.append(res)
        if args.json:
            print(json.dumps(outputs if len(outputs) > 1 else outputs[0], indent=2))
        else:
            for idx, r in enumerate(outputs, 1):
                print(f"[{idx}] mode={r['mode']} verified={r['verified']}")
                for k in ("verified_proof", "program", "answer", "reply", "invalidated_derived"):
                    if r.get(k):
                        print(r[k])
        return 0

    print("IMF Sovereign Closed-Loop Agent REPL (type 'exit' to quit)")
    while True:
        try:
            line = input("sovereign> ").strip()
        except EOFError:
            break
        if not line or line.lower() in ("exit", "quit"):
            break
        res = agent.execute(
            line,
            consolidate=not args.no_consolidate,
            include_portfolio=not args.pure_neural,
        )
        print(json.dumps(res, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
