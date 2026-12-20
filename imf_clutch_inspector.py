#!/usr/bin/env python3
"""
imf_clutch_inspector.py
=======================
CLI for the IMF Clutch Inspector — slice-and-colour diagnostic for inter-dimensional
clutch maps (R^64 -> R^24 MoPE, R^24 -> R^8 -> E8, R^8 <-> R^4 Sym^2/Lambda^2).

Usage:
  python imf_clutch_inspector.py --ckpt checkpoints/imf_nextgen_clutch_768d_wave11_sft.imf \
      --layer clutch24_8 --grid 256 --planes pca,xy,xz --out "$HOME/imf-clutch-inspector-run-01"
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from imf.clutch_inspector import (
    audit_checkpoint_router_and_init_gate,
    inspect_checkpoint,
    train_and_save_paper741_vs_symplectic_tower,
    verify_mandatory_gates,
)


def _parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(
        description="IMF Clutch Inspector — 2-plane slice & 3-channel full-Jacobian diagnostic."
    )
    p.add_argument(
        "--ckpt",
        type=str,
        default="checkpoints/imf_nextgen_clutch_768d_wave11_sft.imf",
        help="Path to trained clutch checkpoint (.imf or standalone stage .pt).",
    )
    p.add_argument(
        "--layer",
        type=str,
        default="clutch24_8",
        help="Clutch stage(s) to inspect (comma-separated): clutch24_8, clutch64_24, clutch8_4.",
    )
    p.add_argument(
        "--grid",
        type=int,
        default=256,
        help="Grid resolution G for G x G sweep across +/- 3 sd (default: 256).",
    )
    p.add_argument(
        "--planes",
        type=str,
        default="pca,xy,xz",
        help="Comma-separated 2-planes to sweep (e.g. pca,xy,xz,rand42).",
    )
    p.add_argument(
        "--probe-n",
        type=int,
        default=4096,
        help="Number of real activation probe points drawn from the layer's distribution (default: 4096).",
    )
    p.add_argument(
        "--block-idx",
        type=int,
        default=0,
        help="Warp block index for block-diagonal clutches (default: 0).",
    )
    p.add_argument(
        "--seed",
        type=int,
        default=42,
        help="Seed for random orthonormal planes and control gates (default: 42).",
    )
    p.add_argument(
        "--out",
        type=str,
        required=False,
        default="benchmark_results/clutch_inspector_run",
        help="Output directory for PNGs, JSON summaries, and Hyperspace JS/HTML viewer.",
    )
    p.add_argument(
        "--gates-only",
        action="store_true",
        help="Run only the mandatory random-init and rank-2 projection control gates and exit.",
    )
    p.add_argument(
        "--compare-paper741",
        action="store_true",
        help="Also train and inspect a matched Paper-741 DissipativeClutch vs SymplecticCayleyClutch pair.",
    )
    p.add_argument(
        "--router-gate",
        action="store_true",
        help="Run standing pre-export MoPE router & embedding-init gate (exits non-zero on violation).",
    )
    p.add_argument(
        "--router-gate-only",
        action="store_true",
        help="Run only --router-gate (skipping 256x256 Jacobian slice rendering) and exit 0 on pass / 2 on fail.",
    )
    return p.parse_args()


def _print_router_gate_table(rg: dict) -> None:
    verdict = "PASS" if rg["passed"] else "FAIL"
    print(
        f"\n[IMF Router & Init Gate: {verdict}] ckpt={rg.get('checkpoint', '<in-memory>')} | "
        f"tokens={rg['eval_tokens']} | tok_embed_std={rg['tok_embed_std']:.4f} "
        f"(max {rg['thresholds']['max_tok_embed_std']:.2f}) | violations={rg['summary']['violation_count']}"
    )
    print(
        f"  {'Layer':<6} {'Active':>7} {'ModalPair':>10} {'ModalShare':>11} "
        f"{'RawLogitStd':>12} {'UpstrCos':>10} {'Status':>10}"
    )
    print("  " + "-" * 74)
    for lyr in rg["layers"]:
        st = "PASS" if lyr["passed"] else ("FAIL:" + ",".join(lyr["failed_checks"]))
        act_str = f"{lyr['active_experts']}/{lyr['num_experts']}"
        pair_str = str(lyr["modal_top2_pair"])
        print(
            f"  L{lyr['layer']:<5} {act_str:>7} {pair_str:>10} {lyr['modal_pair_token_share']:>11.4f} "
            f"{lyr['raw_logit_token_std_mean']:>12.4f} {lyr['upstream_h_moe_cos']:>10.4f} {st:>10}"
        )


def _print_layer_table(report: dict) -> None:
    print(
        f"\n[IMF Clutch Inspector] ckpt={report['checkpoint']} | layer={report['layer_resolved']} "
        f"(R^{report['d_in']} -> R^{report['d_out']}) | N={report['probe_count']} ({report['probe_source']})"
    )
    print(
        f"  {'Plane':<10} {'min_c1':>11} {'median_c1':>11} {'frac(c1<1e-2)':>15} {'med_cond_c2':>13} {'c3_med':>10}"
    )
    print("  " + "-" * 74)
    for p_name, s in report["planes"].items():
        print(
            f"  {p_name:<10} {s['min_c1']:>11.4e} {s['median_c1']:>11.4e} "
            f"{s['frac_c1_below_1e_2']:>15.6f} {s['median_cond_c2']:>13.4f} {s['c3_stats']['median']:>10.4f}"
        )


def main() -> int:
    args = _parse_args()
    out_dir = Path(args.out).expanduser().resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    print("[1/3] Running mandatory Jacobian control gates (random-init & rank-2 projection)...", flush=True)
    gates = verify_mandatory_gates(grid_size=min(64, max(16, args.grid)))
    print(
        f"  [PASS] Gate 1 (random-init): cv_c1={gates['gate1_random_init']['cv_c1']:.5f}, "
        f"median_cond_c2={gates['gate1_random_init']['median_cond_c2']:.5f}"
    )
    print(
        f"  [PASS] Gate 2 (rank-2 proj): min_c1={gates['gate2_rank2_deficient']['min_c1']:.2e}, "
        f"exact_zero_frac={gates['gate2_rank2_deficient']['exact_zero_measure_fraction']:.4f}, "
        f"frac_below_1e_2={gates['gate2_rank2_deficient']['frac_c1_below_1e_2']:.4f}"
    )
    if args.gates_only:
        return 0

    router_gate_report = None
    if args.router_gate or args.router_gate_only:
        print(f"[Router Gate] Auditing {args.ckpt} across {args.probe_n} real held-out tokens...", flush=True)
        router_gate_report = audit_checkpoint_router_and_init_gate(
            ckpt_path=args.ckpt,
            probe_n=args.probe_n,
            raise_on_fail=False,
        )
        _print_router_gate_table(router_gate_report)
        rg_path = out_dir / "router_gate_report.json"
        rg_path.write_text(json.dumps(router_gate_report, indent=2) + "\n", encoding="utf-8")
        print(f"  [WROTE] {rg_path}", flush=True)
        if args.router_gate_only:
            return 0 if bool(router_gate_report["passed"]) else 2

    planes = [p.strip() for p in args.planes.split(",") if p.strip()]
    layers = [l.strip() for l in args.layer.split(",") if l.strip()]

    print(f"[2/3] Inspecting checkpoint: {args.ckpt} across layers={layers}, planes={planes}, G={args.grid}...", flush=True)
    all_reports = {}
    for lyr in layers:
        rep = inspect_checkpoint(
            ckpt_path=args.ckpt,
            layer_name=lyr,
            planes=planes,
            out_dir=out_dir,
            grid_size=args.grid,
            probe_n=args.probe_n,
            block_idx=args.block_idx,
            seed=args.seed,
            run_control_gates=False,  # already verified above
        )
        all_reports[rep["layer_resolved"]] = rep
        _print_layer_table(rep)

    ab_summary = None
    if args.compare_paper741:
        print("\n[3/3] Running matched Paper-741 DissipativeClutch vs SymplecticCayleyClutch comparison...", flush=True)
        ab_dir = out_dir / "paper741_vs_symplectic"
        ckpts = train_and_save_paper741_vs_symplectic_tower(ab_dir, steps_train=240, unroll_steps=16, seed=args.seed)
        ab_summary = {}
        for mode_nm, pt_path in ckpts.items():
            rep_ab = inspect_checkpoint(
                ckpt_path=pt_path,
                layer_name="clutch24_8",
                planes=planes,
                out_dir=ab_dir,
                grid_size=args.grid,
                probe_n=args.probe_n,
                seed=args.seed,
                run_control_gates=False,
            )
            ab_summary[mode_nm] = rep_ab
            _print_layer_table(rep_ab)

    manifest_path = out_dir / "inspector_run_manifest.json"
    manifest_path.write_text(
        json.dumps(
            {
                "gates": gates,
                "router_gate": router_gate_report,
                "inspected_layers": all_reports,
                "paper741_vs_symplectic": ab_summary,
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    print(f"\n[DONE] Artifacts written to: {out_dir} (manifest: {manifest_path})", flush=True)
    if router_gate_report is not None and not bool(router_gate_report["passed"]):
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
