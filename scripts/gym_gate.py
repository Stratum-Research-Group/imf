#!/usr/bin/env python3
"""
scripts/gym_gate.py
IMF MegaGym seal gate, G1 to G8, as specified in section 4 of
`IMF MEGAGYM EXPANSION PROTOCOL` (da4f8b6).

One record in, one record out. Every kernel invocation, its verbatim output,
its exit code and its wall clock are written next to the record, so a block
header can never state a number the records do not support (protocol 3.3).

Gate stages
  G1  statement alone with `by sorry` elaborates
  G2  not trivial: none of `by decide`, `by norm_num`, `by rfl` closes it
  G3  statement + proof compiles (exit 0)
  G4  clean: no sorry/admit/native_decide/axiom, imports inside the allowlist
  G5  `#print axioms` parsed and a subset of the permitted set
  G6  name matches content: origin id present, and the origin declaration is
      not used by the proof (a re-derivation proved by quoting Mathlib's own
      theorem measures nothing)
  G7  reproducible: a fresh process on the same file gives the same axioms
  G8  controls (block level): negated statements must fail G3

The permitted axiom set is part of the gate version string because
`imf/run_megagym_32b.py` permits two axioms and the protocol's G5 permits three.

No number in this module is authored: elapsed times are measured per record,
and the record's own fields are the only source of a block rate.
"""

from __future__ import annotations

import hashlib
import json
import os
import platform
import re
import shutil
import subprocess

TRIVIAL_PROBES = (("decide", "by decide"), ("norm_num", "by norm_num"), ("rfl", "by rfl"))
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

PROTOCOL_COMMIT = "da4f8b6c4d1be7c5729a59da105f68febe75fae7"
GATE_VERSION = "gym-gate/1"
PERMITTED_AXIOMS = ("propext", "Classical.choice", "Quot.sound")
IMPORT_ALLOWLIST_PREFIXES = ("Mathlib", "Lean", "Std", "Batteries", "Aesop", "Qq", "ProofWidgets")
PROOF_BATTERY = (
    "by\n"
    "  first\n"
    "  | assumption\n"
    "  | rfl\n"
    "  | simp_all\n"
    "  | omega\n"
    "  | linarith\n"
    "  | ring\n"
    "  | decide\n"
    "  | norm_num\n"
    "  | aesop\n"
)
# --------------------------------------------------------------------------
# the prover ladder
# --------------------------------------------------------------------------
# Rungs are tried in order and the record keeps the rung that closed it. aesop
# and simp_all come before the fixed battery because they are the two tactics
# that close most Mathlib goals, and a seal has to be attributable: inside
# `first | ... | aesop` nothing records which branch closed the goal. The last
# rung is the unchanged battery, so the ladder is a superset of the old prover.
LADDER_RUNGS: tuple = (
    ("aesop", "by aesop"),
    ("simp_all", "by simp_all"),
    ("battery", PROOF_BATTERY),
)


def ladder_rungs(battery: str = PROOF_BATTERY) -> List[tuple]:
    """(rung name, proof text) in the order they are tried."""
    return [(name, battery if name == "battery" else text) for name, text in LADDER_RUNGS]


def rung_of(proof: str, battery: str = PROOF_BATTERY) -> str:
    """Name the rung a proof text belongs to, or 'custom' when it is none of them."""
    want = normalise_statement(proof)
    for name, text in ladder_rungs(battery):
        if normalise_statement(text) == want:
            return name
    return "custom"


MAX_HEARTBEATS = 400_000

STATUS_SEALED = "SEALED_VERIFIED"
STATUS_FAILED = "FAILED_GATE"
STATUS_NEEDS_REVIEW = "NEEDS_REVIEW"


# --------------------------------------------------------------------------
# text handling
# --------------------------------------------------------------------------

def record_header(imports: List[str], universes: Optional[List[str]] = None) -> str:
    """The exact preamble every record file and every statement probe uses.

    Freeze probes a candidate with this header and the gate elaborates with this
    header, so a statement that survives the freeze cannot fail G1 in the gate.
    """
    lines = ["import %s" % m for m in imports if m]
    lines += ["", "set_option maxHeartbeats %d" % MAX_HEARTBEATS, "set_option autoImplicit false"]
    if universes:
        lines += ["", "universe " + " ".join(universes)]
    return "\n".join(lines) + "\n"


def strip_comments(src: str) -> str:
    """Remove `--` line comments and nested `/- -/` block comments, keeping newlines."""
    out: List[str] = []
    i, n = 0, len(src)
    while i < n:
        if src.startswith("/-", i):
            depth, j = 0, i
            while j < n:
                if src.startswith("/-", j):
                    depth += 1
                    j += 2
                elif src.startswith("-/", j):
                    depth -= 1
                    j += 2
                    if depth == 0:
                        break
                else:
                    j += 1
            out.append("\n" * src[i:j].count("\n"))
            i = j
        elif src.startswith("--", i):
            j = src.find("\n", i)
            j = n if j == -1 else j
            out.append(" " * (j - i))
            i = j
        elif src[i] == '"':
            j = i + 1
            while j < n:
                if src[j] == "\\":
                    j += 2
                    continue
                if src[j] == '"':
                    j += 1
                    break
                j += 1
            out.append(src[i:j])
            i = j
        else:
            out.append(src[i])
            i += 1
    return "".join(out)


def normalise_statement(statement: str) -> str:
    """Comment strip plus whitespace normalisation: the digest input (protocol 3.1)."""
    return " ".join(strip_comments(statement).split())


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def count_sorry(text: str) -> int:
    return len(re.findall(r"\bsorry\b", strip_comments(text)))


# --------------------------------------------------------------------------
# host description (protocol 3.1 requires it on every record)
# --------------------------------------------------------------------------

def host_description() -> str:
    cpu = "unknown cpu"
    try:
        for line in Path("/proc/cpuinfo").read_text().splitlines():
            if line.lower().startswith("model name"):
                cpu = line.split(":", 1)[1].strip()
                break
    except OSError:
        pass
    cores = os.cpu_count() or 0
    ram_gb = 0.0
    try:
        for line in Path("/proc/meminfo").read_text().splitlines():
            if line.startswith("MemTotal:"):
                ram_gb = round(int(line.split()[1]) / (1024 * 1024), 1)
                break
    except OSError:
        pass
    gpu = ""
    if shutil.which("nvidia-smi"):
        try:
            res = subprocess.run(
                ["nvidia-smi", "--query-gpu=name", "--format=csv,noheader"],
                capture_output=True, text=True, timeout=10,
            )
            if res.returncode == 0:
                gpu = ", ".join(s.strip() for s in res.stdout.splitlines() if s.strip())
        except (subprocess.SubprocessError, OSError):
            pass
    parts = [cpu, f"{cores}C", f"{ram_gb}GB", f"Linux {platform.release()}"]
    if gpu:
        parts.append(gpu)
    return ", ".join(parts)


# --------------------------------------------------------------------------
# kernel invocation
# --------------------------------------------------------------------------

class LeanRunner:
    """Runs one .lean file in its own process and keeps the verbatim result."""

    def __init__(self, project_root: Path, lean_cmd: Optional[List[str]] = None):
        self.project_root = Path(project_root)
        self.lean_cmd = list(lean_cmd) if lean_cmd else None

    def command(self, file_path: Path) -> List[str]:
        if self.lean_cmd:
            return self.lean_cmd + [str(file_path)]
        if (self.project_root / "lakefile.lean").exists() or (self.project_root / "lakefile.toml").exists():
            return ["lake", "env", "lean", str(file_path)]
        return ["lean", str(file_path)]

    def run(self, file_path: Path, timeout_s: float) -> Dict[str, Any]:
        cmd = self.command(file_path)
        started = time.time()
        timed_out = False
        try:
            res = subprocess.run(
                cmd, cwd=str(self.project_root), capture_output=True,
                text=True, timeout=timeout_s,
            )
            rc, out, err = res.returncode, res.stdout, res.stderr
        except subprocess.TimeoutExpired as exc:
            timed_out = True
            rc = 124
            out = (exc.stdout or "") if isinstance(exc.stdout, str) else ""
            err = (exc.stderr or "") if isinstance(exc.stderr, str) else ""
        elapsed_ms = int(round((time.time() - started) * 1000))
        return {
            "command": " ".join(cmd),
            "exit_code": rc,
            "stdout": out,
            "stderr": err,
            "elapsed_ms": elapsed_ms,
            "timed_out": timed_out,
        }


# --------------------------------------------------------------------------
# the gate
# --------------------------------------------------------------------------

class SealGate:
    """Applies G1 to G7 to one record and G8 to a block's controls."""

    def __init__(
        self,
        project_root: Path,
        workdir: Path,
        imports: List[str],
        permitted_axioms: List[str] = list(PERMITTED_AXIOMS),
        proof_battery: str = PROOF_BATTERY,
        lean_timeout_s: float = 300.0,
        probe_timeout_s: float = 120.0,
        g7: bool = True,
        ladder: bool = True,
        runner: Optional[LeanRunner] = None,
        host: Optional[str] = None,
    ):
        self.project_root = Path(project_root)
        self.workdir = Path(workdir)
        self.workdir.mkdir(parents=True, exist_ok=True)
        self.imports = list(imports)
        self.permitted_axioms = list(permitted_axioms)
        self.proof_battery = proof_battery
        self.lean_timeout_s = lean_timeout_s
        self.probe_timeout_s = probe_timeout_s
        self.g7 = g7
        self.ladder = ladder
        self.runner = runner or LeanRunner(self.project_root)
        self.host = host or host_description()
        self.gate_version = "%s+axioms=%s" % (GATE_VERSION, "|".join(sorted(self.permitted_axioms)))

    # -- file writers ------------------------------------------------------
    def _write(self, name: str, body: str) -> Path:
        path = self.workdir / name
        path.write_text(body)
        return path

    def _header(self, universes: Optional[List[str]] = None) -> str:
        return record_header(self.imports, universes)

    @staticmethod
    def _record_body(theorem_name: str, statement: str, proof: str) -> str:
        return "theorem %s : %s :=\n%s\n" % (theorem_name, statement.strip(), proof.strip())

    # -- axiom parsing -----------------------------------------------------
    @staticmethod
    def parse_axioms(stdout: str, theorem_name: str) -> Optional[List[str]]:
        """Return the axiom list for theorem_name, or None if no line was printed."""
        for line in stdout.splitlines():
            stripped = line.strip()
            m = re.match(r"^'([^']+)' does not depend on any axioms", stripped)
            if m and m.group(1) == theorem_name:
                return []
            m = re.match(r"^'([^']+)' depends on axioms: \[(.*)\]", stripped)
            if m and m.group(1) == theorem_name:
                return [a.strip() for a in m.group(2).split(",") if a.strip()]
        return None

    # -- stages ------------------------------------------------------------
    def _fail(self, rec: Dict[str, Any], stage: str, detail: str) -> Dict[str, Any]:
        rec["status"] = STATUS_FAILED
        rec["failure_stage"] = stage
        rec["failure_detail"] = detail
        return rec

    def check(self, spec: Dict[str, Any]) -> Dict[str, Any]:
        idx = int(spec.get("record_idx", 0))
        theorem_name = spec.get("theorem_name") or "gym_rec_%06d" % idx
        statement = spec["statement"].strip()
        proof = (spec.get("proof") or self.proof_battery).strip()
        statement_norm = normalise_statement(statement)
        universes = list(spec.get("universes") or [])

        rec: Dict[str, Any] = {
            "record_idx": idx,
            "theorem_name": theorem_name,
            "statement": statement,
            "statement_sha256": sha256_text(statement_norm),
            "proof": proof,
            "proof_sha256": sha256_text(proof),
            "lean_path": str(spec.get("lean_path") or (self.workdir / ("rec_%06d.lean" % idx))),
            "toolchain": spec.get("toolchain", ""),
            "mathlib_rev": spec.get("mathlib_rev", ""),
            "commit": spec.get("commit", ""),
            "run_command": "",
            "kernel_exit_code": None,
            "kernel_axioms_stdout": "",
            "axioms": [],
            "sorry_count": 0,
            "source_class": spec.get("source_class", "mathlib_rederivation"),
            "proof_class": spec.get("proof_class", "tactic"),
            "statement_origin_ref": spec.get("statement_origin_ref", ""),
            "family_label": spec.get("family_label", ""),
            "elapsed_ms": 0,
            "host": self.host,
            "gate_version": self.gate_version,
            "status": STATUS_FAILED,
            "imports": list(self.imports),
            "universes": universes,
            "stages": {},
        }
        started = time.time()

        # G1: the statement alone elaborates
        g1_file = self._write(
            "rec_%06d.g1.lean" % idx,
            self._header(universes) + "\n" + self._record_body(theorem_name, statement, "by sorry"),
        )
        g1 = self.runner.run(g1_file, self.probe_timeout_s)
        rec["stages"]["G1"] = g1
        if g1["timed_out"] or g1["exit_code"] != 0:
            return self._finish(rec, started, self._fail(rec, "G1", self._first_error(g1)))

        # G2: not trivial
        probes = dict(TRIVIAL_PROBES)
        closed_by: List[str] = []
        for name, probe in probes.items():
            path = self._write(
                "rec_%06d.g2_%s.lean" % (idx, name),
                self._header(universes) + "\n" + self._record_body(theorem_name, statement, probe),
            )
            res = self.runner.run(path, self.probe_timeout_s)
            rec["stages"]["G2_" + name] = res
            if res["exit_code"] == 0 and not res["timed_out"]:
                closed_by.append(name)
        if closed_by:
            rec["closed_by_probe"] = closed_by
            return self._finish(rec, started, self._fail(rec, "G2", "closed by " + ", ".join(closed_by)))

        # G3: statement + proof compiles. With the ladder on, every rung is its own
        # invocation, so the record can name the rung that closed it; the first rung
        # that compiles is the proof the record carries into G4 onwards.
        rungs = ladder_rungs(proof) if self.ladder else [("battery", proof)]
        rec["ladder"] = [name for name, _ in rungs]
        g3 = None
        failures: List[str] = []
        rec_file = self._write("rec_%06d.lean" % idx, "")
        for rung_name, rung_proof in rungs:
            body = self._header(universes) + "\n" + self._record_body(theorem_name, statement, rung_proof)
            body += "\n#print axioms %s\n" % theorem_name
            rec_file = self._write("rec_%06d.%s.lean" % (idx, rung_name), body)
            attempt = self.runner.run(rec_file, self.lean_timeout_s)
            rec["stages"]["G3_" + rung_name] = attempt
            if attempt["timed_out"] or attempt["exit_code"] != 0:
                failures.append("%s: %s" % (rung_name, self._first_error(attempt)))
                continue
            g3 = attempt
            proof = rung_proof
            rec["closed_by_rung"] = rung_name
            rec["proof"] = rung_proof
            rec["proof_sha256"] = sha256_text(normalise_statement(rung_proof))
            break
        rec["lean_path"] = str(rec_file)
        rec["run_command"] = " ".join(self.runner.command(rec_file))
        if g3 is None:
            rec["kernel_exit_code"] = 1
            return self._finish(rec, started, self._fail(rec, "G3", "no rung closed it | " + " | ".join(failures)[:800]))
        rec["stages"]["G3"] = g3
        rec["kernel_exit_code"] = g3["exit_code"]
        rec["kernel_stdout"] = g3["stdout"]
        rec["kernel_stderr"] = g3["stderr"]

        # G4: clean
        text = rec_file.read_text()
        cleaned = strip_comments(text)
        problems = []
        for token in ("sorry", "admit", "native_decide"):
            if re.search(r"\b%s\b" % token, cleaned):
                problems.append(token)
        if re.search(r"^\s*axiom\s", cleaned, re.M):
            problems.append("axiom declaration")
        if "declaration uses 'sorry'" in (g3["stdout"] + g3["stderr"]):
            problems.append("lean reported sorry")
        for line in cleaned.splitlines():
            line = line.strip()
            if line.startswith("import "):
                module = line.split(None, 1)[1].strip()
                if not module.startswith(IMPORT_ALLOWLIST_PREFIXES):
                    problems.append("import outside allowlist: " + module)
        rec["sorry_count"] = count_sorry(text)
        if problems:
            return self._finish(rec, started, self._fail(rec, "G4", "; ".join(problems)))

        # G5: axioms
        axioms = self.parse_axioms(g3["stdout"], theorem_name)
        if axioms is None:
            return self._finish(rec, started, self._fail(rec, "G5", "no #print axioms line for %s" % theorem_name))
        rec["axioms"] = axioms
        rec["kernel_axioms_stdout"] = "\n".join(
            l for l in g3["stdout"].splitlines() if l.strip().startswith("'%s'" % theorem_name)
        )
        unauthorised = sorted(set(axioms) - set(self.permitted_axioms))
        if unauthorised:
            return self._finish(rec, started, self._fail(rec, "G5", "unauthorised axioms: " + ", ".join(unauthorised)))

        # G6: name matches content
        origin = rec["statement_origin_ref"]
        if rec["source_class"] == "mathlib_rederivation":
            if not origin:
                return self._finish(rec, started, self._fail(rec, "G6", "mathlib_rederivation without statement_origin_ref"))
            short = origin.split(".")[-1]
            if re.search(r"(?<![\w.'])%s(?![\w'])" % re.escape(short), strip_comments(proof)):
                return self._finish(
                    rec, started,
                    self._fail(rec, "G6", "proof references the origin declaration %s" % origin),
                )
            rec["g6_method"] = "origin_id"
        elif rec["source_class"] == "repo_claim":
            if not (origin and spec.get("reviewer")):
                rec["status"] = STATUS_NEEDS_REVIEW
                rec["failure_stage"] = "G6"
                rec["failure_detail"] = "repo_claim needs statement_origin_ref and reviewer"
                return self._finish(rec, started, rec)
            rec["g6_method"] = "reviewer:" + str(spec.get("reviewer"))
        else:
            rec["g6_method"] = "not_applicable:" + rec["source_class"]

        # G7: reproducible in a fresh process
        if self.g7:
            before = sha256_file(rec_file)
            g7 = self.runner.run(rec_file, self.lean_timeout_s)
            rec["stages"]["G7"] = g7
            if g7["exit_code"] != 0 or g7["timed_out"]:
                return self._finish(rec, started, self._fail(rec, "G7", "re-run failed: " + self._first_error(g7)))
            if sha256_file(rec_file) != before:
                return self._finish(rec, started, self._fail(rec, "G7", "record file changed between runs"))
            again = self.parse_axioms(g7["stdout"], theorem_name)
            if again is None or sorted(again) != sorted(axioms):
                return self._finish(rec, started, self._fail(rec, "G7", "axioms differ on re-run"))

        rec["status"] = STATUS_SEALED
        return self._finish(rec, started, rec)

    @staticmethod
    def _first_error(res: Dict[str, Any]) -> str:
        combined = (res.get("stdout") or "") + "\n" + (res.get("stderr") or "")
        for line in combined.splitlines():
            if "error" in line.lower():
                return line.strip()[:400]
        return (combined.strip().splitlines() or ["no output"])[0][:400]

    def _finish(self, rec: Dict[str, Any], started: float, result: Dict[str, Any]) -> Dict[str, Any]:
        rec["elapsed_ms"] = int(round((time.time() - started) * 1000))
        return result

    # -- G8: controls ------------------------------------------------------
    def check_controls(self, controls: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Each control is a true statement negated: it must fail G3.

        `control_kind` is recorded so a reader knows what kind of false
        statement the gate was shown (protocol 4.1).
        """
        results: List[Dict[str, Any]] = []
        for k, ctl in enumerate(controls):
            name = ctl.get("theorem_name") or "gym_control_%03d" % k
            statement = ctl["statement"].strip()
            body = self._header(ctl.get("universes")) + "\n"
            body += "theorem %s : ¬ (%s) :=\n%s\n" % (name, statement, self.proof_battery.strip())
            path = self._write("control_%03d.lean" % k, body)
            res = self.runner.run(path, self.lean_timeout_s)
            rejected = res["exit_code"] != 0 or res["timed_out"]
            results.append({
                "control_idx": k,
                "theorem_name": name,
                "control_kind": "negated_statement",
                "negates_origin_ref": ctl.get("statement_origin_ref", ""),
                "lean_path": str(path),
                "run_command": " ".join(self.runner.command(path)),
                "exit_code": res["exit_code"],
                "timed_out": res["timed_out"],
                "rejected": rejected,
                "stdout": res["stdout"],
                "stderr": res["stderr"],
                "elapsed_ms": res["elapsed_ms"],
            })
        return results


def controls_for(specs: List[Dict[str, Any]], count: int = 3) -> List[Dict[str, Any]]:
    """Deterministic control set: the first `count` statements of the sample, negated."""
    return [
        {
            "statement": s["statement"],
            "statement_origin_ref": s.get("statement_origin_ref", ""),
            "theorem_name": "gym_control_%03d" % k,
        }
        for k, s in enumerate(specs[:count])
    ]


def seal_block(records: List[Dict[str, Any]], controls: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Protocol 4.2: a block seals only if every record passed and every control failed."""
    sealed = [r for r in records if r["status"] == STATUS_SEALED]
    needs_review = [r for r in records if r["status"] == STATUS_NEEDS_REVIEW]
    failed = [r for r in records if r["status"] == STATUS_FAILED]
    rung_counts: Dict[str, int] = {}
    for r in sealed:
        rung = r.get("closed_by_rung") or "custom"
        rung_counts[rung] = rung_counts.get(rung, 0) + 1
    controls_rejected = [c for c in controls if c["rejected"]]
    gate_broken = [c for c in controls if not c["rejected"]]
    stages: Dict[str, int] = {}
    for r in failed:
        stages[r.get("failure_stage", "?")] = stages.get(r.get("failure_stage", "?"), 0) + 1
    if gate_broken:
        status = STATUS_FAILED
        failure_stage = "G8"
    elif failed or needs_review:
        status = STATUS_FAILED
        failure_stage = max(stages) if stages else "G6"
    else:
        status = STATUS_SEALED
        failure_stage = None
    return {
        "status": status,
        "failure_stage": failure_stage,
        "steps": len(sealed),
        "record_count": len(records),
        "sealed_records": len(sealed),
        "failed_records": len(failed),
        "needs_review_records": len(needs_review),
        "failures_by_stage": stages,
        "sealed_by_rung": rung_counts,
        "control_record_count": len(controls),
        "control_records_rejected": len(controls_rejected),
        "gate_broken_controls": [c["control_idx"] for c in gate_broken],
        "failing_records": [
            {"record_idx": r["record_idx"], "failure_stage": r.get("failure_stage"),
             "failure_detail": r.get("failure_detail")}
            for r in failed + needs_review
        ],
    }


# --------------------------------------------------------------------------
# CLI: one record, or a small list, for manual use and for the tests
# --------------------------------------------------------------------------

def main(argv: Optional[List[str]] = None) -> int:
    import argparse

    ap = argparse.ArgumentParser(description="Apply the MegaGym seal gate (G1-G8) to records.")
    ap.add_argument("--project-root", default=".", help="lake project root (default: cwd)")
    ap.add_argument("--workdir", default="dist/gym/work", help="where record files and kernel output go")
    ap.add_argument("--imports", action="append", default=None,
                    help="import line(s) each record uses; repeatable (default: Mathlib)")
    ap.add_argument("--spec", help="json file holding one record spec or a list of specs")
    ap.add_argument("--limit", type=int, default=None, help="only the first N specs")
    ap.add_argument("--lean-timeout", type=float, default=300.0, help="seconds for a G3/G7 invocation")
    ap.add_argument("--probe-timeout", type=float, default=120.0, help="seconds for a G1/G2 invocation")
    ap.add_argument("--axioms", default=",".join(PERMITTED_AXIOMS),
                    help="permitted axiom set (protocol G5)")
    ap.add_argument("--proof-battery-file", help="file holding the proof text used when a spec has none")
    ap.add_argument("--no-g7", action="store_true", help="skip the reproducibility re-run")
    ap.add_argument("--no-controls", action="store_true", help="skip the G8 control arm")
    ap.add_argument("--out", help="write the json result here")
    args = ap.parse_args(argv)

    root = Path(args.project_root).resolve()
    workdir = Path(args.workdir)
    if not workdir.is_absolute():
        workdir = root / workdir
    battery = PROOF_BATTERY
    if args.proof_battery_file:
        battery = Path(args.proof_battery_file).read_text()
    gate = SealGate(
        project_root=root,
        workdir=workdir,
        imports=[m for m in (args.imports or ["Mathlib"]) if m],
        permitted_axioms=[a for a in args.axioms.split(",") if a],
        proof_battery=battery,
        lean_timeout_s=args.lean_timeout,
        probe_timeout_s=args.probe_timeout,
        g7=not args.no_g7,
    )

    specs: List[Dict[str, Any]] = []
    if args.spec:
        loaded = json.loads(Path(args.spec).read_text())
        specs = loaded if isinstance(loaded, list) else [loaded]
    if args.limit is not None:
        specs = specs[: args.limit]
    if not specs:
        ap.error("--spec is required")

    records = [gate.check(s) for s in specs]
    out: Dict[str, Any] = {
        "gate_version": gate.gate_version,
        "protocol_commit": PROTOCOL_COMMIT,
        "host": gate.host,
        "imports": gate.imports,
        "records": records,
    }
    if not args.no_controls:
        out["controls"] = gate.check_controls(controls_for(specs))
        out["block"] = seal_block(records, out["controls"])
    else:
        out["block"] = seal_block(records, [])

    text = json.dumps(out, indent=2)
    if args.out:
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.out).write_text(text)
    else:
        print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
