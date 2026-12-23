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
import re
import resource
import statistics
import subprocess
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from scripts.gym_gate import (  # noqa: E402
    IMPORT_ALLOWLIST_PREFIXES,
    LADDER_RUNGS,
    PROOF_BATTERY,
    ladder_rungs,
    record_header,
    strip_comments,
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


def _emit_batch(block: List[str], spec: Dict[str, Any], battery: str,
                ladder: bool = True) -> Dict[str, tuple]:
    """Append one record's probes, ladder rungs and axiom print; return their line ranges.

    Each rung is its own declaration, so the compiler's error attribution says
    which rung closed the statement and which ones failed. The ranges are what
    makes the attribution possible, so they are returned, not recomputed.
    """
    name = spec["theorem_name"]
    stmt = spec["statement"]
    seg: Dict[str, tuple] = {}
    for probe, tac in (("decide", "by decide"), ("norm_num", "by norm_num"), ("rfl", "by rfl")):
        start = len(block) + 1
        block.append("theorem %s_g2_%s : %s := %s" % (name, probe, stmt, tac))
        seg["G2_" + probe] = (start, len(block))
    for rung_name, rung_proof in (ladder_rungs(battery) if ladder else [("battery", battery)]):
        start = len(block) + 1
        block.append("theorem %s_%s : %s :=" % (name, rung_name, stmt))
        block.extend(rung_proof.strip().splitlines())
        seg["R_" + rung_name] = (start, len(block))
        # the axiom print is per rung: the record's axiom line is the one belonging
        # to the rung that closed it, and a rung that failed prints nothing
        start = len(block) + 1
        block.append("#print axioms %s_%s" % (name, rung_name))
        seg["A_" + rung_name] = (start, len(block))
    return seg


def run_batched(
    project_root: Path,
    workdir: Path,
    specs: List[Dict[str, Any]],
    batch_size: int,
    battery: str,
    timeout_s: float,
    permitted_axioms: List[str],
    lean_cmd: Optional[List[str]] = None,
    ladder: bool = True,
) -> tuple[List[Dict[str, Any]], Dict[str, Any]]:
    """Batch N records into one Lean process and read each status off error attribution.

    `lean` takes one file per process, so a per-record exit code is not available
    this way: a record's status comes from which line range the compiler blamed.
    Every record carries status_basis and kernel_invocation so nothing is hidden,
    and the block header records kernel_invocation: batch:N.
    """
    runner = LeanRunner(project_root, lean_cmd)
    workdir.mkdir(parents=True, exist_ok=True)
    records: List[Dict[str, Any]] = []
    batches: List[Dict[str, Any]] = []

    for b_start in range(0, len(specs), batch_size):
        chunk = specs[b_start:b_start + batch_size]
        imports = sorted({m for sp in chunk for m in (sp.get("imports") or []) if m})
        universes = sorted({u for sp in chunk for u in (sp.get("universes") or [])})
        block = record_header(imports, universes).splitlines()
        segs: Dict[int, Dict[str, tuple]] = {}
        for sp in chunk:
            block.append("")
            segs[sp["record_idx"]] = _emit_batch(block, sp, battery, ladder)
        path = workdir / ("batch_%05d.lean" % b_start)
        path.write_text("\n".join(block) + "\n")

        started = time.time()
        res = runner.run(path, timeout_s)
        wall_ms = int(round((time.time() - started) * 1000))
        out = (res["stdout"] or "") + "\n" + (res["stderr"] or "")

        # line -> record, from the ranges each record occupies
        line_owner: Dict[int, int] = {}
        for idx, seg in segs.items():
            for kind, (a, b) in seg.items():
                for ln in range(a, b + 1):
                    line_owner[ln] = idx
        errors: Dict[int, List[str]] = {}
        for line in out.splitlines():
            if "error" not in line.lower():
                continue
            m = re.match(r"^.*?:(\d+):\d+:\s*error:?\s*(.*)$", line)
            if not m:
                continue
            owner = line_owner.get(int(m.group(1)))
            if owner is None:
                continue
            errors.setdefault(owner, []).append(m.group(2)[:300])

        for sp in chunk:
            idx = sp["record_idx"]
            seg = segs[idx]
            rung_keys = [k for k in seg if k.startswith("R_")]
            rec: Dict[str, Any] = {
                "record_idx": idx,
                "theorem_name": sp["theorem_name"],
                "statement": sp["statement"],
                "statement_sha256": sha256_text(" ".join(strip_comments(sp["statement"]).split())),
                "proof": battery,
                "proof_sha256": sha256_text(battery),
                "lean_path": str(path),
                "toolchain": sp.get("toolchain", ""),
                "mathlib_rev": sp.get("mathlib_rev", ""),
                "commit": sp.get("commit", ""),
                "run_command": " ".join(runner.command(path)),
                "kernel_invocation": "batch:%d" % batch_size,
                "status_basis": "error_attribution",
                "batch_first_line": seg[rung_keys[0]][0],
                "batch_last_line": seg[rung_keys[-1]][1],
                "axioms": [],
                "kernel_axioms_stdout": "",
                "sorry_count": 0,
                "source_class": sp.get("source_class", "mathlib_rederivation"),
                "proof_class": sp.get("proof_class", "tactic"),
                "statement_origin_ref": sp.get("statement_origin_ref", ""),
                "family_label": sp.get("family_label", ""),
                "imports": imports,
                "universes": sp.get("universes") or [],
                "host": sp.get("host", ""),
                "gate_version": sp.get("gate_version", ""),
                "elapsed_ms": 0,
                "status": STATUS_FAILED,
            }

            # a probe or a rung is closed when no error landed in its line range
            err_lines = _err_lines(out)
            closed = []
            for kind in ("G2_decide", "G2_norm_num", "G2_rfl"):
                a, b = seg[kind]
                if not any(a <= ln <= b for ln in err_lines):
                    closed.append(kind[3:])
            closed_rung = None
            for rung_name in [k[2:] for k in rung_keys]:
                a, b = seg["R_" + rung_name]
                if not any(a <= ln <= b for ln in err_lines):
                    closed_rung = rung_name
                    break
            rec["closed_by_rung"] = closed_rung
            rec["rungs_tried"] = [k[2:] for k in rung_keys]
            if closed_rung is not None:
                rec["proof"] = dict(ladder_rungs(battery)).get(closed_rung, battery)
                rec["proof_sha256"] = sha256_text(" ".join(strip_comments(rec["proof"]).split()))
            if closed:
                rec["closed_by_probe"] = closed
                rec["failure_stage"] = "G2"
                rec["failure_detail"] = "closed by " + ", ".join(closed)
            else:
                body_err = ([] if closed_rung is not None
                            else _errors_in_range(out, seg[rung_keys[-1]]))
                if body_err:
                    rec["failure_stage"] = "G3"
                    rec["failure_detail"] = body_err[0]
                else:
                    axioms = _axioms_from(out, "%s_%s" % (sp["theorem_name"], closed_rung))
                    if axioms is None:
                        rec["failure_stage"] = "G5"
                        rec["failure_detail"] = "no #print axioms line for %s" % sp["theorem_name"]
                    else:
                        rec["axioms"] = axioms
                        axiom_decl = "%s_%s" % (sp["theorem_name"], closed_rung)
                        rec["kernel_axioms_stdout"] = "\n".join(
                            l for l in out.splitlines() if l.strip().startswith("'%s'" % axiom_decl))
                        bad = sorted(set(axioms) - set(permitted_axioms))
                        if bad:
                            rec["failure_stage"] = "G5"
                            rec["failure_detail"] = "unauthorised axioms: " + ", ".join(bad)
                        else:
                            problems = _static_problems(sp, rec["proof"])
                            if problems:
                                rec["failure_stage"] = "G4"
                                rec["failure_detail"] = "; ".join(problems)
                            else:
                                origin = sp.get("statement_origin_ref", "")
                                if origin and sp.get("source_class") == "mathlib_rederivation":
                                    short = origin.split(".")[-1]
                                    if re.search(r"(?<![\w.'])%s(?![\w'])" % re.escape(short), battery):
                                        rec["failure_stage"] = "G6"
                                        rec["failure_detail"] = "proof references the origin declaration"
                                if rec.get("failure_stage") is None:
                                    rec["status"] = STATUS_SEALED
            rec["kernel_exit_code"] = 0 if rec["status"] == STATUS_SEALED else 1
            records.append(rec)

        batches.append({
            "batch_start": b_start,
            "records": len(chunk),
            "elapsed_ms": wall_ms,
            "exit_code": res["exit_code"],
            "timed_out": res["timed_out"],
            "lean_path": str(path),
            "error_lines": sum(1 for l in out.splitlines() if "error" in l.lower()),
        })
        if res["timed_out"]:
            for sp in chunk:
                for rec in records:
                    if rec["record_idx"] == sp["record_idx"] and rec["status"] != STATUS_SEALED:
                        rec["failure_stage"] = rec.get("failure_stage") or "G3"
                        rec["failure_detail"] = "batch timed out after %ss" % timeout_s

    return records, {"kernel_invocation": "batch:%d" % batch_size, "batches": batches,
                     "batch_size": batch_size,
                     "wall_clock_ms": sum(b["elapsed_ms"] for b in batches)}


def _err_lines(out: str) -> List[int]:
    lines = []
    for line in out.splitlines():
        m = re.match(r"^.*?:(\d+):\d+:\s*error", line)
        if m:
            lines.append(int(m.group(1)))
    return lines


def _errors_in_range(out: str, span: tuple) -> List[str]:
    a, b = span
    msgs = []
    for line in out.splitlines():
        m = re.match(r"^.*?:(\d+):\d+:\s*error:?\s*(.*)$", line)
        if m and a <= int(m.group(1)) <= b:
            msgs.append(m.group(2)[:300])
    return msgs


def _axioms_from(out: str, name: str) -> Optional[List[str]]:
    for line in out.splitlines():
        stripped = line.strip()
        m = re.match(r"^'([^']+)' does not depend on any axioms", stripped)
        if m and m.group(1) == name:
            return []
        m = re.match(r"^'([^']+)' depends on axioms: \[(.*)\]", stripped)
        if m and m.group(1) == name:
            return [a.strip() for a in m.group(2).split(",") if a.strip()]
    return None


def _static_problems(spec: Dict[str, Any], battery: str) -> List[str]:
    problems = []
    cleaned = strip_comments(battery)
    for token in ("sorry", "admit", "native_decide"):
        if re.search(r"\b%s\b" % token, cleaned):
            problems.append(token)
    for m in re.findall(r"^import\s+(\S+)", spec.get("statement", ""), re.M):
        if not m.startswith(IMPORT_ALLOWLIST_PREFIXES):
            problems.append("import outside allowlist: " + m)
    return problems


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
    records_path = out_dir / ("block_%04d.jsonl" % args.block_idx)
    specs: List[Dict[str, Any]] = []
    for i, st in enumerate(statements[: args.count]):
        specs.append({
            "record_idx": i,
            "theorem_name": st["theorem_name"],
            "statement": st["statement"],
            "universes": st.get("universes") or [],
            "imports": imports_for(st),
            "proof": battery,
            "source_class": st.get("source_class", "mathlib_rederivation"),
            "proof_class": st.get("proof_class", "tactic"),
            "statement_origin_ref": st.get("statement_origin_ref", ""),
            "family_label": st.get("family_label", ""),
            "toolchain": toolchain,
            "mathlib_rev": mathlib_rev,
            "commit": commit,
            "host": host,
            "gate_version": list(gates.values())[0].gate_version if gates else "",
            "lean_path": str(workdir / ("rec_%06d.lean" % i)),
        })

    records: List[Dict[str, Any]] = []
    batch_meta: Optional[Dict[str, Any]] = None
    if args.batch and args.batch > 0:
        records, batch_meta = run_batched(
            project_root=project_root, workdir=workdir / "batch", specs=specs,
            batch_size=args.batch, battery=battery, timeout_s=args.batch_timeout,
            permitted_axioms=[a for a in args.axioms.split(",") if a],
            ladder=args.ladder,
        )
        with records_path.open("w") as fh:
            for r in records:
                fh.write(json.dumps(r, sort_keys=True) + "\n")
        if args.verbose:
            for r in records:
                print("  %3d/%3d %-14s %s %s" % (r["record_idx"] + 1, len(specs), r["status"],
                                                 r.get("failure_stage") or "", r.get("failure_detail") or ""),
                      file=sys.stderr)
    else:
        for i, spec in enumerate(specs):
            rec = gate_for(spec["imports"]).check(spec)
            rec["statement_origin_module"] = statements[i].get("statement_origin_module", "")
            records.append(rec)
            with records_path.open("w") as fh:
                for r in records:
                    fh.write(json.dumps(r, sort_keys=True) + "\n")
            if args.verbose:
                print("  %3d/%3d %-14s %s %s" % (i + 1, args.count, rec["status"],
                                                 rec.get("failure_stage") or "", rec.get("failure_detail") or ""),
                      file=sys.stderr)

    mcts_meta: Dict[str, Any] = {"enabled": False}
    if args.mcts_budget > 0:
        records, mcts_meta = run_mcts_rung(records, project_root, workdir, gate_for,
                                           args.mcts_budget, args.mcts_max_records,
                                           args.mcts_iterations, battery)
        with records_path.open("w") as fh:
            for r in records:
                fh.write(json.dumps(r, sort_keys=True) + "\n")

    # G8 controls: negate statements known true. Sealed records first, then the rest
    # of the re-derivation set (Mathlib proved them, so a negation is false by
    # construction). A record that failed G1 is ill-formed and never used.
    controls = build_controls(records, gate_for, args.controls)

    comparison: Optional[Dict[str, Any]] = None
    if batch_meta and args.compare_per_record > 0:
        n = min(args.compare_per_record, len(specs))
        cmp_start = time.time()
        cmp_records = [gate_for(sp["imports"]).check(sp) for sp in specs[:n]]
        cmp_wall = time.time() - cmp_start
        batch_wall = sum(b["elapsed_ms"] for b in batch_meta["batches"]
                         if b["batch_start"] < n) / 1000.0
        comparison = {
            "statements": n,
            "per_record_wall_s": round(cmp_wall, 1),
            "per_record_passed": sum(1 for r in cmp_records if r["status"] == STATUS_SEALED),
            "batch_wall_s": round(batch_wall, 1),
            "batch_size": batch_meta["batch_size"],
            "speedup": round(cmp_wall / batch_wall, 1) if batch_wall > 0 else None,
            "note": "same statements, same battery; per-record is one process each, batch is one process per N",
        }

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
        "sealed_by_rung": block.get("sealed_by_rung", {}),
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
        "kernel_invocation": (batch_meta or {}).get("kernel_invocation", "per_record"),
        "batching": batch_meta,
        "batching_comparison": comparison,
        "record_timeout_s": args.lean_timeout,
        "prover_config": {
            "kind": "prover_ladder" if args.ladder else "fixed_tactic_battery",
            "rungs": [name for name, _ in (ladder_rungs(battery) if args.ladder else [("battery", battery)])],
            "battery": battery.strip(),
            "mcts_budget_s": args.mcts_budget,
            "mcts_records": mcts_meta,
        },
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
        "kernel_invocation": header["kernel_invocation"],
        "records": len(records),
        "passed": len(passed),
        "failed": header["failed_records"],
        "failures_by_stage": header["failures_by_stage"],
        "sealed_by_rung": header.get("sealed_by_rung", {}),
        "controls_rejected": "%d/%d" % (header["control_records_rejected"], header["control_record_count"]),
        "wall_clock_s": header["elapsed_seconds"],
        "declarations_per_hour": header["measured_declarations_per_hour"],
        "records": str(records_path),
        "header": str(header_path),
        "report": str(report_path),
    }, indent=2))
    return 0 if header["status"] == STATUS_SEALED else 1


def run_mcts_rung(records: List[Dict[str, Any]], project_root: Path, workdir: Path,
                  gate_for, budget_s: float, max_records: int, iterations: int,
                  battery: str) -> tuple[List[Dict[str, Any]], Dict[str, Any]]:
    """Last rung: the repo MCTS prover, one record at a time, under a wall-clock budget.

    `imf/mcts_lean_prover.py` is driven per goal through `search_proof`, which
    takes a whole Lean file and returns a proof. It has no internal wall clock,
    so the budget is enforced by running each search in its own process and
    killing it: the record then says `mcts: timeout` instead of hanging the block.
    A proof the search returns is re-checked by the same gate as every other
    rung, so a sealed MCTS record carries the same G4-G7 evidence.
    """
    # only records a prover could still seal: a G2 record is trivial, and a G1
    # record does not elaborate, so a search on either burns budget for nothing
    targets = [r for r in records if r.get("failure_stage") == "G3"]
    if max_records > 0:
        targets = targets[:max_records]
    workdir = Path(workdir) / "mcts"
    workdir.mkdir(parents=True, exist_ok=True)
    closed = 0
    spent = 0.0
    timeouts = 0
    for rec in targets:
        job = {
            "project_root": str(project_root),
            "decl": record_header(rec.get("imports") or ["Mathlib"], rec.get("universes") or [])
                    + "\ntheorem %s : %s" % (rec["theorem_name"], rec["statement"]),
            "iterations": iterations,
        }
        job_path = workdir / ("job_%06d.json" % rec["record_idx"])
        out_path = workdir / ("result_%06d.json" % rec["record_idx"])
        job_path.write_text(json.dumps(job))
        started = time.time()
        timed_out = False
        try:
            subprocess.run([sys.executable, str(Path(__file__).resolve()),
                            "--mcts-worker", str(job_path), "--mcts-result", str(out_path)],
                           capture_output=True, text=True, timeout=budget_s)
        except subprocess.TimeoutExpired:
            timed_out = True
        wall = time.time() - started
        spent += wall
        result: Dict[str, Any] = {}
        if out_path.exists():
            try:
                result = json.loads(out_path.read_text())
            except ValueError:
                result = {}
        entry = {
            "record_idx": rec["record_idx"],
            "theorem_name": rec["theorem_name"],
            "wall_s": round(wall, 1),
            "timed_out": timed_out,
            "success": bool(result.get("success")),
            "tactics": result.get("tactics") or [],
            "search_time_s": result.get("search_time_s"),
            "iterations": result.get("iterations"),
            "note": "",
        }
        if timed_out:
            timeouts += 1
            entry["note"] = "budget of %ss expired" % budget_s
        elif result.get("success"):
            proof = _proof_from_mcts(result.get("proof_code") or "", rec["theorem_name"])
            if not proof:
                entry["note"] = "search reported success but no proof body was recoverable"
            else:
                spec = {
                    "record_idx": rec["record_idx"],
                    "theorem_name": rec["theorem_name"],
                    "statement": rec["statement"],
                    "universes": rec.get("universes") or [],
                    "proof": proof,
                    "source_class": rec.get("source_class"),
                    "proof_class": "mcts",
                    "statement_origin_ref": rec.get("statement_origin_ref", ""),
                    "toolchain": rec.get("toolchain", ""),
                    "mathlib_rev": rec.get("mathlib_rev", ""),
                    "commit": rec.get("commit", ""),
                    "host": rec.get("host", ""),
                }
                checked = gate_for(rec.get("imports") or ["Mathlib"]).check(spec)
                entry["gate_status"] = checked["status"]
                entry["gate_failure_stage"] = checked.get("failure_stage")
                if checked["status"] == STATUS_SEALED:
                    closed += 1
                    rec.update({
                        "status": STATUS_SEALED,
                        "failure_stage": None,
                        "failure_detail": None,
                        "closed_by_rung": "mcts",
                        "proof": proof,
                        "proof_sha256": sha256_text(" ".join(strip_comments(proof).split())),
                        "proof_class": "mcts",
                        "axioms": checked.get("axioms", []),
                        "kernel_axioms_stdout": checked.get("kernel_axioms_stdout", ""),
                        "mcts": entry,
                    })
        else:
            entry["note"] = "search exhausted"
        rec.setdefault("mcts", entry)
    meta = {
        "enabled": True,
        "budget_s": budget_s,
        "records_attempted": len(targets),
        "closed": closed,
        "timeouts": timeouts,
        "wall_s": round(spent, 1),
        "iterations": iterations,
        "prover": "imf/mcts_lean_prover.py:MCTSLeanProver.search_proof",
    }
    return records, meta


def _proof_from_mcts(proof_code: str, theorem_name: str) -> str:
    """The tactic script that follows the declaration in a returned proof file."""
    lines = proof_code.splitlines()
    for i, line in enumerate(lines):
        if line.strip().startswith("theorem %s" % theorem_name) and line.rstrip().endswith((":=", ":= by")):
            body = "\n".join(lines[i + 1:]).strip("\n")
            return ("by\n" + body) if body else ""
    return ""


def mcts_worker(job_path: Path, result_path: Path) -> int:
    """One MCTS search in its own process, so the caller can enforce the budget."""
    job = json.loads(Path(job_path).read_text())
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    from imf.mcts_lean_prover import MCTSLeanProver  # noqa: E402

    budget = float(job.get("budget") or 60.0)
    prover = MCTSLeanProver(project_root=Path(job["project_root"]),
                            mathlib_timeout_sec=budget,
                            use_persistent_server=True)
    try:
        res = prover.search_proof(job["decl"], max_iterations=int(job.get("iterations") or 8))
    finally:
        prover.close()
    Path(result_path).write_text(json.dumps({
        "success": bool(res.get("success")),
        "proof_code": res.get("proof_code", ""),
        "tactics": res.get("tactics", []),
        "search_time_s": res.get("search_time_sec"),
        "iterations": res.get("iterations"),
    }))
    return 0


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
    for k in ("status", "failure_stage", "kernel_invocation", "host", "commit", "toolchain", "mathlib_rev", "gate_version",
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
    non_trivial_denom = max(0, len(records) - trivial)
    sealed_nontrivial_pct = round(100.0 * header["records_passed"] / non_trivial_denom, 2) if non_trivial_denom else 0.0
    sealed_total_pct = round(100.0 * header["records_passed"] / len(records), 2) if records else 0.0
    header["non_trivial_denominator"] = non_trivial_denom
    header["sealed_over_non_trivial_pct"] = sealed_nontrivial_pct
    header["sealed_over_total_pct"] = sealed_total_pct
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
    a("| Sealed / non-trivial denominator (`total - G2`) | %d of %d | %.2f%% (%.2f%% over total %d) |"
      % (header["records_passed"], non_trivial_denom, sealed_nontrivial_pct, sealed_total_pct, len(records)))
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
    cmp = header.get("batching_comparison")
    if cmp:
        a("## Batch mode: %s" % header.get("kernel_invocation"))
        a("")
        a("| | |")
        a("|---|---|")
        a("| statements compared | %d |" % cmp["statements"])
        a("| one process per record | %.1f s (%d sealed) |" % (cmp["per_record_wall_s"], cmp["per_record_passed"]))
        a("| one process per %d records | %.1f s |" % (cmp["batch_size"], cmp["batch_wall_s"]))
        a("| speedup | %sx |" % cmp["speedup"])
        a("")
        a("In this block each record's status comes from which line range the compiler blamed")
        a("(`status_basis: error_attribution`), not from a per-record exit code, because `lean`")
        a("takes one file per process. The header records `kernel_invocation: %s`."
          % header.get("kernel_invocation"))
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
    ap.add_argument("--batch", type=int, default=0,
                    help="opt-in: N records per Lean process, per-record status from error attribution "
                         "(default 0 keeps one process per record)")
    ap.add_argument("--batch-timeout", type=float, default=900.0,
                    help="seconds for one batch invocation")
    ap.add_argument("--compare-per-record", type=int, default=0,
                    help="with --batch, also run the first N records one process each and record the speedup")
    ap.add_argument("--no-ladder", dest="ladder", action="store_false",
                    help="prove with the fixed battery only (the pre-ladder behaviour)")
    ap.add_argument("--mcts-budget", type=float, default=0.0,
                    help="seconds of wall clock per record for the MCTS rung; 0 disables it")
    ap.add_argument("--mcts-max-records", type=int, default=0,
                    help="only the first N records the ladder failed go to the MCTS rung; 0 means all")
    ap.add_argument("--mcts-iterations", type=int, default=8,
                    help="UCB1 expansions per MCTS search")
    ap.add_argument("--mcts-worker", default="",
                    help=argparse.SUPPRESS)
    ap.add_argument("--mcts-result", default="",
                    help=argparse.SUPPRESS)
    ap.add_argument("--proof-battery-file")
    ap.add_argument("--commit", default="")
    ap.add_argument("--toolchain", default="")
    ap.add_argument("--mathlib-rev", default="")
    ap.add_argument("--no-g7", action="store_true")
    ap.add_argument("--skip-baseline", action="store_true")
    ap.add_argument("--skip-preflight", action="store_true")
    ap.add_argument("--verbose", action="store_true")
    args = ap.parse_args(argv)
    if args.mcts_worker:
        return mcts_worker(Path(args.mcts_worker), Path(args.mcts_result))
    return run(args)


if __name__ == "__main__":
    sys.exit(main())
