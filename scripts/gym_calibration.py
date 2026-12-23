#!/usr/bin/env python3
"""
scripts/gym_calibration.py
The calibration block (protocol 6.3): the G1-G8 gate applied to a frozen sample,
with a report that replaces every authored throughput estimate in 6.2.

What it measures, and what it does not
  - The sample is Mathlib re-derivations: the statement is kept, the proof is
    removed, and a fixed tactic battery stands in for the prover. So the number
    this writes is the **Mathlib re-derivation rate** on this host. It is not a
    rate for architectural claims authored from IMF or WEFT (protocol 7.1 c),
    which are search-limited rather than gate-limited.
  - Nothing is authored: the rate is passed records over measured wall clock,
    and the block header carries no number the records do not support (3.3).

Order of operations, which is the point of the thing
  1. the statement set is loaded and its sha256 is compared with the freeze
     header; a mismatch aborts before any kernel call (2.4)
  2. the proof battery is preflighted once, so a bad tactic name is a config
     error and not 200 record failures
  3. the import cost of one record is measured on its own, so the report can
     say how much of each record is Mathlib import
  4. each record runs the gate in its own process (3.4), controls are generated
     from the first three statements and must all be rejected (G8)
  5. the records, the block header and the report are written

Usage (from the repo root):
    python3 scripts/gym_calibration.py --count 200
"""

from __future__ import annotations

import argparse
import hashlib
import json
import resource
import statistics
import subprocess
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from scripts.gym_gate import (  # noqa: E402
    PROOF_BATTERY,
    STATUS_FAILED,
    STATUS_SEALED,
    LeanRunner,
    SealGate,
    controls_for,
    host_description,
    seal_block,
    sha256_file,
    sha256_text,
)

CALIB_VERSION = "gym-calibration/1"
DEFAULT_STATEMENTS = "dist/gym/statements/mathlib-rederivation-calib-20261223.jsonl"


def load_statement_set(path: Path) -> tuple[List[Dict[str, Any]], Dict[str, Any]]:
    """Load the frozen set and check its digest against the freeze header."""
    if not path.exists():
        raise SystemExit("statement set not found: %s\nRun scripts/gym_freeze.py first." % path)
    header_path = path.with_suffix(".freeze.json")
    if not header_path.exists():
        raise SystemExit("no freeze header next to %s; refusing to run an unfrozen set" % path)
    header = json.loads(header_path.read_text())
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    if digest != header.get("statement_set_sha256"):
        raise SystemExit(
            "statement set digest does not match its freeze header\n  file:   %s\n  frozen: %s"
            % (digest, header.get("statement_set_sha256"))
        )
    records = [json.loads(line) for line in path.read_text().splitlines() if line.strip()]
    return records, header


def peak_child_rss_mb() -> float:
    return round(resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss / 1024.0, 1)


def preflight(gate: SealGate, imports: List[str], workdir: Path) -> Dict[str, Any]:
    """Prove the battery and the import set work before any record is blamed."""
    runner = gate.runner
    body = "\n".join("import %s" % m for m in imports if m)
    body += "\n\nset_option maxHeartbeats 400000\n\n"
    body += "example (p : Prop) (h : p) : p :=\n%s\n" % gate.proof_battery
    path = workdir / "_preflight_battery.lean"
    path.write_text(body)
    res = runner.run(path, gate.probe_timeout_s)
    return {
        "ok": res["exit_code"] == 0 and not res["timed_out"],
        "exit_code": res["exit_code"],
        "elapsed_ms": res["elapsed_ms"],
        "stderr": res["stderr"][:2000],
        "stdout": res["stdout"][:2000],
        "command": res["command"],
    }


def measure_import_baseline(gate: SealGate, imports: List[str], workdir: Path, runs: int = 3) -> Dict[str, Any]:
    """Cost of the imports alone, so the report can separate import from gate."""
    body = "\n".join("import %s" % m for m in imports if m) + "\n"
    path = workdir / "_import_baseline.lean"
    path.write_text(body)
    times = []
    for _ in range(max(1, runs)):
        res = gate.runner.run(path, gate.probe_timeout_s)
        if res["exit_code"] != 0:
            return {"ok": False, "stderr": res["stderr"][:1000], "runs": times}
        times.append(res["elapsed_ms"])
    return {"ok": True, "runs": times, "median_ms": int(statistics.median(times))}


def batching_probe(gate: SealGate, specs: List[Dict[str, Any]], workdir: Path, size: int) -> Optional[Dict[str, Any]]:
    """One process, many statements: what a single-process driver would save.

    Not a sealed block. Per-statement status is read off the error attribution,
    which is why this is a probe and not the gate: a block needs a per-record
    exit code, and lean takes one file per process.
    """
    if size <= 0 or not specs:
        return None
    chosen = specs[:size]
    imports = chosen[0].get("imports") or []
    body = "\n".join("import %s" % m for m in imports if m) + "\n\n"
    body += "set_option maxHeartbeats 400000\n\n"
    for s in chosen:
        for u in s.get("universes") or []:
            body += "universe %s\n" % u
        body += "theorem %s : %s :=\n%s\n\n" % (s["theorem_name"], s["statement"], gate.proof_battery.strip())
    path = workdir / "_batching_probe.lean"
    path.write_text(body)
    res = gate.runner.run(path, gate.lean_timeout_s * max(1, len(chosen)))
    errors = sum(1 for line in (res["stdout"] + res["stderr"]).splitlines() if "error" in line.lower())
    return {
        "statements": len(chosen),
        "elapsed_ms": res["elapsed_ms"],
        "exit_code": res["exit_code"],
        "error_lines": errors,
        "note": "one process, one import, per-statement status only from error attribution",
    }


def project(rate_per_hour: float) -> Dict[str, Any]:
    """The 32B projection with its arithmetic on the page (protocol 6.2, 6.4)."""
    per_day = rate_per_hour * 24.0
    per_working_day = rate_per_hour * 8.0
    days_to_32b = 32_000_000_000 / per_day if per_day > 0 else None
    return {
        "measured_declarations_per_hour": round(rate_per_hour, 2),
        "projected_per_day_24h": round(per_day, 1),
        "projected_per_working_day_8h": round(per_working_day, 1),
        "days_to_32b_24h": None if days_to_32b is None else round(days_to_32b, 1),
        "years_to_32b_24h": None if days_to_32b is None else round(days_to_32b / 365.0, 1),
        "arithmetic": (
            "per_day = rate_per_hour x 24; days_to_32b = 32,000,000,000 / per_day; "
            "years = days / 365. One machine, one process at a time, no parallelism assumed."
        ),
    }


def run(args: argparse.Namespace) -> int:
    project_root = Path(args.project_root).resolve()
    statement_path = Path(args.statements)
    if not statement_path.is_absolute():
        statement_path = project_root / statement_path
    statements, freeze_header = load_statement_set(statement_path)
    if len(statements) < args.count:
        print("frozen set holds %d statements, --count asks for %d; freezing more first"
              % (len(statements), args.count), file=sys.stderr)
        args.count = len(statements)

    out_dir = Path(args.out_dir)
    if not out_dir.is_absolute():
        out_dir = project_root / out_dir
    out_dir.mkdir(parents=True, exist_ok=True)
    workdir = out_dir / ("work_block_%04d" % args.block_idx)

    commit = args.commit or _git_commit(project_root)
    toolchain = args.toolchain or _read_or_empty(project_root / "lean-toolchain")
    mathlib_rev = args.mathlib_rev or _manifest_digest(project_root / "lake-manifest.json")
    host = host_description()

    battery = PROOF_BATTERY
    if args.proof_battery_file:
        battery = Path(args.proof_battery_file).read_text()

    gates: Dict[tuple, SealGate] = {}

    def gate_for(imports: List[str]) -> SealGate:
        key = tuple(imports)
        if key not in gates:
            gates[key] = SealGate(
                project_root=project_root,
                workdir=workdir / ("imp_%d" % len(gates)),
                imports=list(imports),
                permitted_axioms=[a for a in args.axioms.split(",") if a],
                proof_battery=battery,
                lean_timeout_s=args.lean_timeout,
                probe_timeout_s=args.probe_timeout,
                g7=not args.no_g7,
                host=host,
            )
        return gates[key]

    def imports_for(st: Dict[str, Any]) -> List[str]:
        if args.import_mode == "mathlib":
            return ["Mathlib"]
        return list(st.get("imports") or ["Mathlib"])

    started_at = time.strftime("%Y-%m-%dT%H:%M:%S%z")
    wall_start = time.time()

    # 2. battery preflight
    first_imports = imports_for(statements[0])
    pre = preflight(gate_for(first_imports), first_imports, workdir) if not args.skip_preflight else {"ok": True, "skipped": True}
    if not pre.get("ok"):
        print("preflight failed: the battery or the import set does not compile\n%s" % pre.get("stderr", ""),
              file=sys.stderr)
        return 4

    # 3. import cost on its own
    baseline = measure_import_baseline(gate_for(first_imports), first_imports, workdir) \
        if not args.skip_baseline else {"ok": False, "skipped": True}

    # 4. records
    records: List[Dict[str, Any]] = []
    records_path = out_dir / ("block_%04d.jsonl" % args.block_idx)
    specs: List[Dict[str, Any]] = []
    for i, st in enumerate(statements[: args.count]):
        spec = {
            "record_idx": i,
            "theorem_name": st["theorem_name"],
            "statement": st["statement"],
            "universes": st.get("universes") or [],
            "proof": battery,
            "source_class": st.get("source_class", "mathlib_rederivation"),
            "proof_class": st.get("proof_class", "tactic"),
            "statement_origin_ref": st.get("statement_origin_ref", ""),
            "family_label": st.get("family_label", ""),
            "toolchain": toolchain,
            "mathlib_rev": mathlib_rev,
            "commit": commit,
            "lean_path": str(workdir / ("rec_%06d.lean" % i)),
        }
        specs.append(spec)
        rec = gate_for(imports_for(st)).check(spec)
        rec["statement_origin_module"] = st.get("statement_origin_module", "")
        records.append(rec)
        with records_path.open("w") as fh:
            for r in records:
                fh.write(json.dumps(r, sort_keys=True) + "\n")
        if args.verbose:
            print("  %3d/%3d %-14s %s %s" % (i + 1, args.count, rec["status"],
                                             rec.get("failure_stage") or "", rec.get("failure_detail") or ""),
                  file=sys.stderr)

    # G8 controls: negate statements known true. Sealed records first, then the rest
    # of the re-derivation set (Mathlib proved them, so a negation is false by
    # construction). A record that failed G1 is ill-formed and never used.
    controls = build_controls(records, gate_for, args.controls)

    block = seal_block(records, controls)
    wall_seconds = time.time() - wall_start

    passed = [r for r in records if r["status"] == STATUS_SEALED]
    rate_per_hour = (len(passed) / wall_seconds * 3600.0) if wall_seconds > 0 else 0.0
    elapsed_sum_s = sum(r["elapsed_ms"] for r in records) / 1000.0
    rate_from_records = (len(passed) / elapsed_sum_s * 3600.0) if elapsed_sum_s > 0 else 0.0

    gate_output_path = out_dir / ("block_%04d.gate.json" % args.block_idx)
    gate_output = {
        "gate_version": list(gates.values())[0].gate_version,
        "protocol_commit": "da4f8b6c4d1be7c5729a59da105f68febe75fae7",
        "statement_set_sha256": freeze_header.get("statement_set_sha256"),
        "statement_set": str(statement_path),
        "import_mode": args.import_mode,
        "record_timeout_s": args.lean_timeout,
        "probe_timeout_s": args.probe_timeout,
        "g7": not args.no_g7,
        "preflight": pre,
        "import_baseline": baseline,
        "controls": controls,
        "records_status": [
            {"record_idx": r["record_idx"], "status": r["status"],
             "failure_stage": r.get("failure_stage"), "failure_detail": r.get("failure_detail")}
            for r in records
        ],
    }
    gate_output_path.write_text(json.dumps(gate_output, indent=2, sort_keys=True))

    batch = batching_probe(gate_for(first_imports), specs, workdir, args.batching_probe) \
        if args.batching_probe > 0 else None

    header = {
        "block_idx": args.block_idx,
        "round_id": args.round_id,
        "block_size_declarations": args.count,
        "record_count": len(records),
        "steps": block["steps"],
        "status": block["status"],
        "failure_stage": block["failure_stage"],
        "failures_by_stage": block["failures_by_stage"],
        "sealed_records": block["sealed_records"],
        "failed_records": block["failed_records"],
        "needs_review_records": block["needs_review_records"],
        "control_record_count": block["control_record_count"],
        "control_records_rejected": block["control_records_rejected"],
        "failing_records": block["failing_records"],
        "statement_set_sha256": freeze_header.get("statement_set_sha256"),
        "statement_set": str(statement_path),
        "sample_kind": freeze_header.get("sample_kind"),
        "gate_version": list(gates.values())[0].gate_version,
        "gate_output_sha256": sha256_file(gate_output_path),
        "records_sha256": sha256_file(records_path),
        "commit": commit,
        "toolchain": toolchain,
        "mathlib_rev": mathlib_rev,
        "host": host,
        "started_at": started_at,
        "finished_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "elapsed_seconds": round(wall_seconds, 1),
        "steps_per_sec": round(len(passed) / wall_seconds, 4) if wall_seconds > 0 else 0.0,
        "measured_declarations_per_hour": round(rate_per_hour, 2),
        "declarations_per_hour_from_record_elapsed": round(rate_from_records, 2),
        "peak_child_rss_mb": peak_child_rss_mb(),
        "import_mode": args.import_mode,
        "record_timeout_s": args.lean_timeout,
        "prover_config": {"kind": "fixed_tactic_battery", "battery": battery.strip()},
        "note": (
            "Measured Mathlib re-derivation rate on this host. Not a rate for architectural "
            "claims authored from IMF or WEFT (protocol 7.1 c)."
        ),
    }
    header_path = out_dir / ("block_%04d.header.json" % args.block_idx)
    header_path.write_text(json.dumps(header, indent=2, sort_keys=True) + "\n")

    report = build_report(header, records, controls, baseline, batch, pre, freeze_header)
    report_path = out_dir / ("block_%04d.report.md" % args.block_idx)
    report_path.write_text(report)
    (out_dir / ("block_%04d.report.json" % args.block_idx)).write_text(
        json.dumps({"header": header, "projection": project(rate_per_hour),
                    "import_baseline": baseline, "batching_probe": batch}, indent=2, sort_keys=True))

    print(json.dumps({
        "block_idx": args.block_idx,
        "status": header["status"],
        "records": len(records),
        "passed": len(passed),
        "failed": header["failed_records"],
        "failures_by_stage": header["failures_by_stage"],
        "controls_rejected": "%d/%d" % (header["control_records_rejected"], header["control_record_count"]),
        "wall_clock_s": header["elapsed_seconds"],
        "declarations_per_hour": header["measured_declarations_per_hour"],
        "records": str(records_path),
        "header": str(header_path),
        "report": str(report_path),
    }, indent=2))
    return 0 if header["status"] == STATUS_SEALED else 1


def build_controls(records: List[Dict[str, Any]], gate_for, count: int) -> List[Dict[str, Any]]:
    """Negated statements that must fail G3 (protocol G8, 4.1).

    A control is only meaningful on a statement known to be true: sealed first,
    then any record of the re-derivation set whose statement was not rejected at
    G1. The record each control negates is written next to it.
    """
    pool = [r for r in records if r["status"] == STATUS_SEALED]
    pool += [r for r in records
             if r["status"] != STATUS_SEALED
             and r.get("failure_stage") != "G1"
             and r.get("source_class") == "mathlib_rederivation"]
    controls: List[Dict[str, Any]] = []
    for k, r in enumerate(pool[:count]):
        ctl = {
            "statement": r["statement"],
            "universes": r.get("universes") or [],
            "statement_origin_ref": r.get("statement_origin_ref", ""),
            "theorem_name": "gym_control_%03d" % k,
        }
        for res in gate_for(r.get("imports") or ["Mathlib"]).check_controls([ctl]):
            res["negates_record_idx"] = r["record_idx"]
            res["negates_record_status"] = r["status"]
            res["negates_origin_ref"] = r.get("statement_origin_ref", "")
            controls.append(res)
    return controls


def build_report(header: Dict[str, Any], records: List[Dict[str, Any]], controls: List[Dict[str, Any]],
                 baseline: Dict[str, Any], batch: Optional[Dict[str, Any]], pre: Dict[str, Any],
                 freeze_header: Dict[str, Any]) -> str:
    passed = [r for r in records if r["status"] == STATUS_SEALED]
    elapsed = [r["elapsed_ms"] for r in records]
    import_ms = baseline.get("median_ms") if baseline.get("ok") else None
    proj = project(header["measured_declarations_per_hour"])
    lines: List[str] = []
    a = lines.append

    a("# Calibration block %04d (%s)" % (header["block_idx"], header["round_id"]))
    a("")
    a("| field | value |")
    a("|---|---|")
    for k in ("status", "failure_stage", "host", "commit", "toolchain", "mathlib_rev", "gate_version",
              "statement_set", "statement_set_sha256", "started_at", "finished_at", "elapsed_seconds"):
        if header.get(k) not in (None, ""):
            a("| %s | `%s` |" % (k, header[k]))
    a("")
    a("## Records")
    a("")
    a("| | |")
    a("|---|---|")
    a("| attempted | %d |" % len(records))
    a("| passed (G1-G7, sealed) | %d |" % len(passed))
    a("| failed | %d |" % header["failed_records"])
    a("| needs review (G6) | %d |" % header["needs_review_records"])
    a("| controls rejected (G8) | %d of %d |" % (header["control_records_rejected"],
                                                  header["control_record_count"]))
    a("")
    if header["failures_by_stage"]:
        a("Failures by stage (the failing stage is kept, not dropped):")
        a("")
        a("| stage | records |")
        a("|---|---|")
        for stage, count in sorted(header["failures_by_stage"].items()):
            a("| %s | %d |" % (stage, count))
        a("")
        a("First failing records:")
        a("")
        for f in header["failing_records"][:15]:
            a("- rec %03d, %s: %s" % (f["record_idx"], f.get("failure_stage"), (f.get("failure_detail") or "")[:200]))
        a("")
    trivial = header["failures_by_stage"].get("G2", 0)
    c1_limit = max(5, int(round(0.025 * max(1, len(records)))))
    if len(records) < 200:
        c1_verdict = "informational: the protocol's bar is 5 in 200, this block has %d" % len(records)
    else:
        c1_verdict = "pass" if trivial < c1_limit else "FAIL: the statement source is wrong, not the prover"
    a("## Calibration verdicts (protocol 6.3)")
    a("")
    a("| | | |")
    a("|---|---|---|")
    a("| C1, statements already closed by decide/norm_num/rfl | %d of %d | %s |"
      % (trivial, len(records), c1_verdict))
    a("| C3, controls rejected | %d of %d | %s |"
      % (header["control_records_rejected"], header["control_record_count"],
         "pass" if header["control_records_rejected"] == header["control_record_count"] else "FAIL: the gate is broken"))
    a("| C2, throughput | see below | measured, no pass/fail |")
    a("")
    a("C1's bar in the protocol is fewer than 5 trivial statements in 200. A block smaller than 200")
    a("reports the count and no verdict, because the same fraction of a small block is not the same test.")
    a("")
    a("## Rate")
    a("")
    a("| | |")
    a("|---|---|")
    a("| wall clock | %.1f s |" % header["elapsed_seconds"])
    a("| pass rate | %.1f%% (%d of %d) |" % (100.0 * len(passed) / max(1, len(records)), len(passed), len(records)))
    a("| measured declarations per hour | %.2f |" % header["measured_declarations_per_hour"])
    a("| passed per hour of gate time (sum of per-record elapsed_ms) | %.2f |"
      % header["declarations_per_hour_from_record_elapsed"])
    a("| projected per 24 h | %.1f |" % proj["projected_per_day_24h"])
    a("| projected per 8 h working day | %.1f |" % proj["projected_per_working_day_8h"])
    a("| 32,000,000,000 at that rate | %s days (%s years) |" % (proj["days_to_32b_24h"], proj["years_to_32b_24h"]))
    a("")
    a("Arithmetic: %s" % proj["arithmetic"])
    a("")
    a("## Cost of one record")
    a("")
    a("| | |")
    a("|---|---|")
    if elapsed:
        a("| per-record mean | %.0f ms |" % statistics.mean(elapsed))
        a("| per-record median | %.0f ms |" % statistics.median(elapsed))
        a("| per-record min / max | %d / %d ms |" % (min(elapsed), max(elapsed)))
    if import_ms is not None:
        a("| imports alone (median of %d runs) | %d ms |" % (len(baseline["runs"]), import_ms))
        if elapsed and statistics.mean(elapsed) > 0:
            a("| import share of the mean record | %.0f%% |"
              % (100.0 * import_ms / statistics.mean(elapsed)))
    a("| peak RSS of one kernel invocation | %.0f MB |" % header["peak_child_rss_mb"])
    a("| record timeout | %s s |" % header["record_timeout_s"])
    a("")
    if batch:
        a("## One process instead of one process per record")
        a("")
        a("| | |")
        a("|---|---|")
        a("| statements in the probe | %d |" % batch["statements"])
        a("| one-process wall clock | %d ms |" % batch["elapsed_ms"])
        if elapsed:
            per_record = statistics.mean(elapsed) * batch["statements"]
            a("| the same statements one process each (mean x n) | %.0f ms |" % per_record)
            if batch["elapsed_ms"] > 0:
                a("| saving | %.1fx |" % (per_record / batch["elapsed_ms"]))
        a("")
        a("The probe is not a sealed block: per-statement status comes from error attribution, and a")
        a("block needs a per-record exit code (protocol 3.4). `lean` accepts one file per process,")
        a("which is why the gate runs one process per record.")
        a("")
    a("## What this number is, and is not")
    a("")
    a("- It is the **Mathlib re-derivation rate** on this host: statements lifted from Mathlib at")
    a("  the pinned revision with the proof removed, closed by a fixed tactic battery.")
    a("- It is not a rate for architectural claims authored from IMF or WEFT (protocol 7.1 c);")
    a("  those are search-limited, not gate-limited, and no measurement here covers them.")
    a("- Proofs here are battery closures, so every sealed record is `proof_class: tactic`. The")
    a("  sample's difficulty is not graded beyond G2 rejecting what `decide`/`norm_num`/`rfl` close.")
    a("- Nothing in this report is authored: every rate comes from the per-record `elapsed_ms`.")
    a("")
    a("## Reproduce")
    a("")
    a("```")
    a("python3 scripts/gym_freeze.py --count 200        # writes the statement set and its digest")
    a("python3 scripts/gym_calibration.py --count 200   # runs the gate over the frozen set")
    a("```")
    a("")
    return "\n".join(lines) + "\n"


def _git_commit(root: Path) -> str:
    try:
        res = subprocess.run(["git", "rev-parse", "HEAD"], cwd=str(root), capture_output=True, text=True, timeout=20)
        return res.stdout.strip() if res.returncode == 0 else ""
    except (subprocess.SubprocessError, OSError):
        return ""


def _read_or_empty(path: Path) -> str:
    try:
        return path.read_text().strip()
    except OSError:
        return ""


def _manifest_digest(path: Path) -> str:
    if not path.exists():
        return ""
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Run the MegaGym calibration block (protocol 6.3).")
    ap.add_argument("--project-root", default=".")
    ap.add_argument("--statements", default=DEFAULT_STATEMENTS)
    ap.add_argument("--count", type=int, default=200)
    ap.add_argument("--block-idx", type=int, default=29)
    ap.add_argument("--round-id", default="calib-" + time.strftime("%Y%m%d") + "-1")
    ap.add_argument("--out-dir", default="dist/gym/blocks")
    ap.add_argument("--import-mode", choices=["origin", "mathlib"], default="origin",
                    help="origin: import the module the statement came from; mathlib: import all of Mathlib")
    ap.add_argument("--lean-timeout", type=float, default=120.0)
    ap.add_argument("--probe-timeout", type=float, default=120.0)
    ap.add_argument("--axioms", default="propext,Classical.choice,Quot.sound")
    ap.add_argument("--controls", type=int, default=3)
    ap.add_argument("--batching-probe", type=int, default=20,
                    help="statements for the one-process probe; 0 disables it")
    ap.add_argument("--proof-battery-file")
    ap.add_argument("--commit", default="")
    ap.add_argument("--toolchain", default="")
    ap.add_argument("--mathlib-rev", default="")
    ap.add_argument("--no-g7", action="store_true")
    ap.add_argument("--skip-baseline", action="store_true")
    ap.add_argument("--skip-preflight", action="store_true")
    ap.add_argument("--verbose", action="store_true")
    args = ap.parse_args(argv)
    return run(args)


if __name__ == "__main__":
    sys.exit(main())
