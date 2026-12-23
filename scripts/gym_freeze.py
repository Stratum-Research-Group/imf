#!/usr/bin/env python3
"""
scripts/gym_freeze.py
Freeze and digest a statement set before any prover touches it (protocol 2.4).

The sample this script builds is a set of Mathlib re-derivations: the statement
is kept, the proof is removed. Selection is mechanical and deterministic given
the Mathlib revision, so two machines with the same revision freeze the same
statements:

  1. every `Mathlib/**/*.lean` file is ordered by sha256 of its repository
     relative path (a stable, topic-blind order, not alphabetical);
  2. from each file, walking the namespace stack, the first `theorem`/`lemma`
     declarations that are not `private` are taken, up to --per-file;
  3. each candidate is resolved with Lean itself: `#check @Name` under an import
     of the module that declares it, with `pp.fullNames` so the printed type is
     self-contained;
  4. the printed type becomes the statement. Nothing is retyped, nothing is
     computed from an answer, and no proof is kept.

Output is a jsonl of statement records plus a freeze header holding the digest
of that file. `gym_calibration.py` refuses to run unless the digest still
matches, which is what stops the 200 statements changing between machines.

Usage (from the repo root, with Mathlib already fetched):
    python3 scripts/gym_freeze.py --count 200
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from scripts.gym_gate import record_header  # noqa: E402

FREEZE_VERSION = "gym-freeze/1"
DEFAULT_OUT = "dist/gym/statements/mathlib-rederivation-calib-20261223.jsonl"
DEFAULT_BATTERY_IMPORTS = ["Mathlib.Tactic.Linarith", "Mathlib.Tactic.Ring"]
DECL_RE = re.compile(
    r"^(?:@\[[^\]]*\]\s*)?(?:protected\s+|noncomputable\s+|nonrec\s+)*"
    r"(theorem|lemma)\s+([A-Za-z_][\w.'!?]*)"
)
NAMESPACE_RE = re.compile(r"^namespace\s+([A-Za-z_][\w.']*)\s*$")
END_RE = re.compile(r"^end(?:\s+([A-Za-z_][\w.']*))?\s*$")
UNIVERSE_RE = re.compile(r"\bu_(\d+)\b")


def strip_comments(src: str) -> str:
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


def module_of(rel_path: str) -> str:
    """Mathlib/Algebra/Group/Defs.lean -> Mathlib.Algebra.Group.Defs"""
    return rel_path[: -len(".lean")].replace("/", ".")


def declarations_in(src: str) -> List[str]:
    """Fully qualified theorem/lemma names, in source order, skipping private ones."""
    stack: List[str] = []
    names: List[str] = []
    for raw in strip_comments(src).splitlines():
        line = raw.strip()
        if not line:
            continue
        m = NAMESPACE_RE.match(line)
        if m:
            stack.append(m.group(1))
            continue
        m = END_RE.match(line)
        if m and stack:
            stack.pop()
            continue
        if raw.startswith(" ") or raw.startswith("\t"):
            # a declaration indented inside a section is still a declaration
            pass
        m = DECL_RE.match(line)
        if m and "private" not in line.split(m.group(1))[0]:
            name = m.group(2)
            if name.startswith("_"):
                continue
            names.append(".".join(stack + [name]) if stack else name)
    return names


def order_files(root: Path) -> List[Path]:
    files = sorted(root.rglob("*.lean"))
    return sorted(files, key=lambda p: hashlib.sha256(str(p.relative_to(root)).encode()).hexdigest())


def resolve_types(
    project_root: Path,
    modules: List[str],
    names: List[str],
    lean_cmd: Optional[List[str]],
    timeout_s: float,
) -> Dict[str, str]:
    """Ask Lean for the fully printed type of each name, under one import block.

    Several modules per process, so the import cost is paid once per chunk
    rather than once per statement.
    """
    body = ["import %s" % m for m in modules]
    body += ["", "set_option pp.fullNames true", ""]
    for name in names:
        body.append("#check @%s" % name)
    tmp = project_root / ".gym_freeze_probe.lean"
    tmp.write_text("\n".join(body) + "\n")
    cmd = (lean_cmd or ["lake", "env", "lean"]) + [str(tmp)]
    try:
        res = subprocess.run(cmd, cwd=str(project_root), capture_output=True, text=True, timeout=timeout_s)
        out, err, rc = res.stdout, res.stderr, res.returncode
    except subprocess.TimeoutExpired:
        out, err, rc = "", "timeout", 124
    finally:
        try:
            tmp.unlink()
        except OSError:
            pass

    types: Dict[str, str] = {}
    current: Optional[str] = None
    for line in out.splitlines():
        m = re.match(r"^@([\w.'!?]+)\s*:\s*(.*)$", line)
        if m:
            current = m.group(1)
            types[current] = m.group(2).strip()
        elif current is not None and line[:1] in (" ", "\t") and line.strip():
            types[current] += " " + line.strip()
        else:
            current = None
    return types


def probe_elaborates(
    project_root: Path,
    imports: List[str],
    universes: List[str],
    statements: List[Dict[str, str]],
    lean_cmd: Optional[List[str]],
    timeout_s: float,
) -> Dict[str, str]:
    """G1 at freeze time: each statement alone, with the proof replaced by sorry.

    One process per chunk, one line per statement, so an error is attributed to a
    line and therefore to a statement. Returns {origin_ref: reason} for the
    candidates that did not elaborate; a candidate absent from the result passed.
    """
    header = record_header(imports, universes)
    body = [header]
    line_of: Dict[int, str] = {}
    line_no = header.count("\n") + 1
    for st in statements:
        body.append("theorem %s : %s := by sorry" % (st["theorem_name"], st["statement"]))
        line_of[line_no] = st["statement_origin_ref"]
        line_no += 1
    tmp = project_root / ".gym_freeze_probe_g1.lean"
    tmp.write_text("\n".join(body) + "\n")
    cmd = (lean_cmd or ["lake", "env", "lean"]) + [str(tmp)]
    try:
        res = subprocess.run(cmd, cwd=str(project_root), capture_output=True, text=True, timeout=timeout_s)
        out = (res.stdout or "") + "\n" + (res.stderr or "")
    except subprocess.TimeoutExpired:
        out = ""
        for ref in line_of.values():
            out += "%s:0:0: error: probe timed out after %ss\n" % (tmp, timeout_s)
    finally:
        try:
            tmp.unlink()
        except OSError:
            pass

    rejected: Dict[str, str] = {}
    for line in out.splitlines():
        if "error" not in line.lower():
            continue
        m = re.match(r"^.*?:(\d+):\d+:\s*error:?\s*(.*)$", line)
        if not m:
            continue
        start = int(m.group(1))
        ref = None
        for ln in sorted(line_of):
            if ln <= start:
                ref = line_of[ln]
        if ref is None:
            continue
        rejected.setdefault(ref, "%s: %s" % (Path(str(tmp)).name + ":" + m.group(1), m.group(2)[:300]))
    return rejected


TRIVIAL_PROBES = (("decide", "by decide"), ("norm_num", "by norm_num"), ("rfl", "by rfl"))


from gym_gate import TRIVIAL_PROBES

def probe_trivial(
    project_root: Path,
    imports: List[str],
    universes: List[str],
    statements: List[Dict[str, str]],
    lean_cmd: Optional[List[str]],
    timeout_s: float,
) -> Dict[str, str]:
    """Reject a candidate a single closing tactic already proves.

    The gate rejects such a record at G2, so freezing it spends a block slot on a
    statement that can never seal: the same reason G1 rejections are dropped here.
    Three declarations per statement, one line each, so the compiler's line number
    names the statement and the tactic that closed it.
    """
    header = record_header(imports, universes)
    body = [header]
    line_of: Dict[int, tuple] = {}
    line_no = header.count("\n") + 1
    for st in statements:
        for probe, tac in TRIVIAL_PROBES:
            body.append("theorem %s_g2_%s : %s := %s"
                        % (st["theorem_name"], probe, st["statement"], tac))
            line_of[line_no] = (st["statement_origin_ref"], probe)
            line_no += 1
    tmp = project_root / ".gym_freeze_probe_g2.lean"
    tmp.write_text("\n".join(body) + "\n")
    cmd = (lean_cmd or ["lake", "env", "lean"]) + [str(tmp)]
    try:
        res = subprocess.run(cmd, cwd=str(project_root), capture_output=True, text=True, timeout=timeout_s)
        out = (res.stdout or "") + "\n" + (res.stderr or "")
    except subprocess.TimeoutExpired:
        out = ""
    finally:
        try:
            tmp.unlink()
        except OSError:
            pass

    blamed: set = set()
    for line in out.splitlines():
        if "error" not in line.lower():
            continue
        m = re.match(r"^.*?:(\d+):\d+:\s*error", line)
        if not m:
            continue
        start = int(m.group(1))
        for ln in sorted(line_of):
            if ln == start:
                blamed.add(line_of[ln])
    closed: Dict[str, str] = {}
    for ref, probe in line_of.values():
        if (ref, probe) not in blamed:
            closed.setdefault(ref, probe)
    return closed


def normalise(text: str) -> str:
    return " ".join(strip_comments(text).split())


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _reason_histogram(rejects: List[Dict[str, str]]) -> List[Dict[str, Any]]:
    """Group rejection reasons so the freeze report says what went wrong, not just how many."""
    buckets: Dict[str, int] = {}
    for r in rejects:
        reason = r.get("reason", "")
        head = re.sub(r"^[^:]*:\d+:\s*", "", reason)
        head = re.sub(r"\s+", " ", head)[:120]
        buckets[head] = buckets.get(head, 0) + 1
    return [{"reason": k, "count": v} for k, v in sorted(buckets.items(), key=lambda kv: -kv[1])]


def _write_set(out_path: Path, records: List[Dict[str, Any]], header: Optional[Dict[str, Any]] = None) -> str:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    payload = "\n".join(json.dumps(r, sort_keys=True) for r in records) + ("\n" if records else "")
    out_path.write_text(payload)
    digest = hashlib.sha256(payload.encode()).hexdigest()
    if header is not None:
        header["statement_count"] = len(records)
        header["statement_set_sha256"] = digest
        header["complete"] = header.get("requested_count") is not None and len(records) >= header["requested_count"]
        out_path.with_suffix(".freeze.json").write_text(json.dumps(header, indent=2) + "\n")
    return digest


def build(args: argparse.Namespace) -> int:
    project_root = Path(args.project_root).resolve()
    mathlib_dir = Path(args.mathlib_dir)
    if not mathlib_dir.is_absolute():
        mathlib_dir = project_root / mathlib_dir
    if not mathlib_dir.is_dir():
        print("Mathlib source not found at %s; run `lake exe cache get` and `lake update` first." % mathlib_dir,
              file=sys.stderr)
        return 2

    started = time.time()
    files = order_files(mathlib_dir)

    out_path = Path(args.out)
    if not out_path.is_absolute():
        out_path = project_root / out_path
    prior: List[Dict[str, Any]] = []
    if args.resume and out_path.exists():
        prior = [json.loads(l) for l in out_path.read_text().splitlines() if l.strip()]
        print("resuming: %d statements already frozen" % len(prior), file=sys.stderr)

    # pass 1: candidates, in the deterministic file order
    candidates: List[Tuple[str, str, str]] = []   # (module, decl name, repo-relative file)
    target = int(args.count * args.oversample) + args.count
    for path in files:
        if len(candidates) >= target:
            break
        rel = str(path.relative_to(mathlib_dir))
        module = module_of(rel)
        if not module.startswith("Mathlib."):
            continue
        try:
            src = path.read_text()
        except (OSError, UnicodeDecodeError):
            continue
        names = declarations_in(src)[: args.per_file]
        for name in names:
            candidates.append((module, name, "Mathlib/" + rel.split("Mathlib/", 1)[-1]))

    header: Dict[str, Any] = {
        "freeze_version": FREEZE_VERSION,
        "statement_set": str(out_path),
        "requested_count": args.count,
        "sample_kind": "mathlib_rederivation",
        "selection_rule": (
            "Mathlib/**/*.lean ordered by sha256 of the repo-relative path; from each file the "
            "first --per-file non-private theorem/lemma declarations; each resolved with "
            "`#check @Name` under an import of its own module; statement kept, proof removed; "
            "candidates that do not elaborate with the proof removed (G1) or that `decide`, "
            "`norm_num` or `rfl` alone closes (G2) are dropped at freeze."
        ),
        "per_file": args.per_file,
        "mathlib_dir": str(mathlib_dir),
        "mathlib_rev": args.mathlib_rev,
        "toolchain": args.toolchain,
        "commit": args.commit,
        "battery_imports": list(args.battery_imports),
    }

    # pass 2: resolve in chunks, one Lean process per chunk of modules
    records: List[Dict[str, Any]] = list(prior)
    seen: set[str] = {r["statement_origin_ref"] for r in prior}
    g1_rejects: List[Dict[str, str]] = []
    trivial_rejects: List[Dict[str, str]] = []
    rejected_refs: set[str] = set()
    trivial_refs: set[str] = set()
    if prior:
        existing = out_path.with_suffix(".freeze.json")
        if existing.exists():
            try:
                prior_header = json.loads(existing.read_text())
                g1_rejects = list(prior_header.get("g1_rejections") or [])
                rejected_refs = {r["statement_origin_ref"] for r in g1_rejects}
                trivial_rejects = list(prior_header.get("triviality_rejections") or [])
                trivial_refs = {r["statement_origin_ref"] for r in trivial_rejects}
            except (OSError, ValueError):
                pass
    chunk_size = max(1, args.chunk_modules)
    chunks = [candidates[i:i + chunk_size * args.per_file] for i in range(0, len(candidates), chunk_size * args.per_file)]
    unresolved = 0
    for chunk in chunks:
        if len(records) >= args.count:
            break
        names = [n for _, n, _ in chunk]
        if all(n in seen or n in rejected_refs or n in trivial_refs for n in names):
            continue  # already frozen or already rejected; do not pay for the import again
        modules = sorted({m for m, _, _ in chunk})
        types = resolve_types(project_root, modules, names, args.lean_cmd, args.lean_timeout)
        if not types:
            unresolved += len(names)
            continue

        # every record in the chunk carries the chunk's imports, so the G1 probe
        # below runs under exactly the imports the gate will use
        chunk_imports = list(modules) + list(args.battery_imports)
        candidates: List[Dict[str, Any]] = []
        for module, name, rel_file in chunk:
            stmt = types.get(name)
            if not stmt or name in seen or name in rejected_refs or name in trivial_refs:
                continue
            stmt = normalise(stmt)
            candidates.append({
                "theorem_name": "gym_calib_%03d" % (len(records) + len(candidates)),
                "statement": stmt,
                "statement_sha256": sha256_text(stmt),
                "universes": sorted({"u_" + m for m in UNIVERSE_RE.findall(stmt)}),
                "imports": chunk_imports,
                "source_class": "mathlib_rederivation",
                "proof_class": "tactic",
                "statement_origin_ref": name,
                "statement_origin_module": module,
                "statement_origin_file": rel_file,
            })
        if not candidates:
            continue

        # G1 at freeze time: a statement that does not elaborate with its proof
        # removed never enters the frozen set, so the gate cannot report G1.
        chunk_universes = sorted({u for c in candidates for u in c["universes"]})
        rejects = probe_elaborates(project_root, chunk_imports, chunk_universes,
                                   candidates, args.lean_cmd, args.lean_timeout)
        if args.drop_trivial:
            trivial = probe_trivial(project_root, chunk_imports, chunk_universes,
                                    [c for c in candidates if c["statement_origin_ref"] not in rejects],
                                    args.lean_cmd, args.lean_timeout)
        else:
            trivial = {}
        for cand in candidates:
            ref = cand["statement_origin_ref"]
            if ref in trivial:
                trivial_refs.add(ref)
                trivial_rejects.append({
                    "statement_origin_ref": ref,
                    "statement_origin_module": cand["statement_origin_module"],
                    "statement_origin_file": cand["statement_origin_file"],
                    "reason": "closes with %s alone" % trivial[ref],
                })
                continue
            if ref in rejects:
                rejected_refs.add(ref)
                g1_rejects.append({
                    "statement_origin_ref": ref,
                    "statement_origin_module": cand["statement_origin_module"],
                    "statement_origin_file": cand["statement_origin_file"],
                    "reason": rejects[ref],
                })
                continue
            if len(records) >= args.count:
                break
            seen.add(ref)
            cand["record_idx"] = len(records)
            records.append(cand)
        if args.verbose:
            print("  chunk of %2d modules -> %3d statements resolved" % (len(modules), len(records)), file=sys.stderr)
        header.update({"statement_count": len(records), "requested_count": args.count,
                       "g1_rejected_count": len(g1_rejects), "g1_rejections": g1_rejects,
                       "trivial_rejected_count": len(trivial_rejects),
                       "triviality_rejections": trivial_rejects})
        _write_set(out_path, records, header)  # incremental: a kill costs one chunk, not the run

    elapsed = time.time() - started
    out_path.parent.mkdir(parents=True, exist_ok=True)
    lines = [json.dumps(r, sort_keys=True) for r in records]
    payload = "\n".join(lines) + ("\n" if lines else "")
    out_path.write_text(payload)
    digest = hashlib.sha256(payload.encode()).hexdigest()

    manifest = dict(header)
    manifest.update({
        "g1_rejected_count": len(g1_rejects),
        "g1_rejections": g1_rejects,
        "g1_rejection_reasons": _reason_histogram(g1_rejects),
        "trivial_rejected_count": len(trivial_rejects),
        "triviality_rejections": trivial_rejects,
        "triviality_rejection_reasons": _reason_histogram(trivial_rejects),
        "drop_trivial": bool(args.drop_trivial),
        "candidate_count": len(candidates),
        "unresolved_candidates": unresolved,
        "frozen_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "freeze_wall_clock_s": round(elapsed, 1),
        "note": (
            "This is the Mathlib re-derivation rate only. It says nothing about the rate for "
            "architectural claims authored from IMF or WEFT (protocol 7.1 c)."
        ),
    })
    manifest_path = out_path.with_suffix(".freeze.json")
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n")
    print(json.dumps({k: manifest[k] for k in
                      ("statement_set", "statement_count", "statement_set_sha256",
                       "g1_rejected_count", "trivial_rejected_count", "freeze_wall_clock_s")}, indent=2))
    if g1_rejects:
        print("G1 at freeze: %d candidate(s) rejected, never entered the set." % len(g1_rejects),
              file=sys.stderr)
        for row in manifest["g1_rejection_reasons"][:5]:
            print("  %3d  %s" % (row["count"], row["reason"][:100]), file=sys.stderr)
    if len(records) < args.count:
        print("Only %d of %d statements resolved." % (len(records), args.count), file=sys.stderr)
        return 1
    return 0


def verify(project_root: Path, statement_set: Path) -> int:
    """Recompute the digest and compare it with the freeze header."""
    manifest_path = statement_set.with_suffix(".freeze.json")
    if not manifest_path.exists():
        print("no freeze header at %s" % manifest_path, file=sys.stderr)
        return 2
    manifest = json.loads(manifest_path.read_text())
    digest = hashlib.sha256(statement_set.read_bytes()).hexdigest()
    ok = digest == manifest.get("statement_set_sha256")
    print(json.dumps({"statement_set": str(statement_set), "digest": digest,
                      "frozen_digest": manifest.get("statement_set_sha256"), "match": ok}, indent=2))
    return 0 if ok else 3


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Freeze a Mathlib re-derivation statement set.")
    ap.add_argument("--project-root", default=".")
    ap.add_argument("--mathlib-dir", default=".lake/packages/mathlib")
    ap.add_argument("--out", default=DEFAULT_OUT)
    ap.add_argument("--count", type=int, default=200)
    ap.add_argument("--per-file", type=int, default=2)
    ap.add_argument("--chunk-modules", type=int, default=8)
    ap.add_argument("--oversample", type=float, default=1.6)
    ap.add_argument("--battery-imports", default=",".join(DEFAULT_BATTERY_IMPORTS))
    ap.add_argument("--lean-cmd", nargs="*", default=None, help="override, e.g. --lean-cmd lean")
    ap.add_argument("--lean-timeout", type=float, default=600.0)
    ap.add_argument("--mathlib-rev", default="")
    ap.add_argument("--toolchain", default="")
    ap.add_argument("--commit", default="")
    ap.add_argument("--verify", action="store_true", help="only recompute and compare the digest")
    ap.add_argument("--resume", action="store_true", help="keep statements already in --out")
    ap.add_argument("--keep-trivial", dest="drop_trivial", action="store_false",
                    help="freeze candidates that decide/norm_num/rfl alone would close "
                         "(they can only ever fail G2, so the default drops them)")
    ap.add_argument("--verbose", action="store_true")
    args = ap.parse_args(argv)
    args.battery_imports = [m for m in args.battery_imports.split(",") if m]
    root = Path(args.project_root).resolve()
    if args.verify:
        path = Path(args.out)
        return verify(root, path if path.is_absolute() else root / path)
    return build(args)


if __name__ == "__main__":
    sys.exit(main())
