#!/usr/bin/env python3
"""
scripts/verify_gym_corpus_claims.py
Independently checks arithmetic claims and (optionally) provenance triples
across MegaGym `.tar.zst` block archives.

Checks:
  - `Nat.gcd (a) (b) = c` using a hand-written Euclidean algorithm (independent of `math.gcd`).
  - `(a * b) % m = r` using Python integer arithmetic.
  - Optional `--check-triples`: regenerates `(step_id, family, statement)` from
    `imf.gym_32_families.generate_step_theorem`.

Exits non-zero if any arithmetic claim is false, any triple mismatches, or no
matching arithmetic claims are found in an archive.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
PAT_GCD = re.compile(r"Nat\.gcd\s*\((\d+)\)\s*\((\d+)\)\s*=\s*(\d+)")
PAT_MOD = re.compile(r"\((\d+)\s*\*\s*(\d+)\)\s*%\s*(\d+)\s*=\s*(\d+)")


def euclid_gcd(a: int, b: int) -> int:
    while b:
        a, b = b, a % b
    return a


def verify_archive(tar_path: Path, check_triples: bool = False) -> tuple[int, int, int, int, int, int]:
    fam_to_idx = None
    gen_fn = None
    if check_triples:
        sys.path.insert(0, str(REPO_ROOT))
        from imf.gym_32_families import GYM_32_FAMILY_SPECS, generate_step_theorem

        fam_to_idx = {spec[0]: i for i, spec in enumerate(GYM_32_FAMILY_SPECS)}
        gen_fn = generate_step_theorem

    m_blk = re.search(r"block_(\d+)", tar_path.name)
    block_idx = int(m_blk.group(1)) if m_blk else None

    proc = subprocess.Popen(["tar", "--zstd", "-xOf", str(tar_path)], stdout=subprocess.PIPE)
    assert proc.stdout is not None

    tot = gcd_ok = gcd_bad = mod_ok = mod_bad = triple_bad = 0
    for raw in proc.stdout:
        tot += 1
        rec = json.loads(raw)
        stmt = rec.get("statement", "")

        if check_triples and block_idx is not None and fam_to_idx is not None and gen_fn is not None:
            sid = rec["step_id"]
            fam = rec["family"]
            gen = gen_fn(fam_to_idx[fam], sid, block_idx)
            if (sid, fam, stmt) != (sid, gen["family"], gen["statement"]):
                triple_bad += 1

        mg = PAT_GCD.search(stmt)
        if mg:
            a, b, c = int(mg.group(1)), int(mg.group(2)), int(mg.group(3))
            if euclid_gcd(a, b) == c:
                gcd_ok += 1
            else:
                gcd_bad += 1
            continue

        mm = PAT_MOD.search(stmt)
        if mm:
            a, b, mval, r = int(mm.group(1)), int(mm.group(2)), int(mm.group(3)), int(mm.group(4))
            if mval != 0 and (a * b) % mval == r:
                mod_ok += 1
            else:
                mod_bad += 1

    rc = proc.wait()
    if rc != 0:
        raise RuntimeError(f"tar --zstd failed on {tar_path} with exit code {rc}")
    return tot, gcd_ok, gcd_bad, mod_ok, mod_bad, triple_bad


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify MegaGym corpus arithmetic claims and triples.")
    parser.add_argument("archives", nargs="+", type=Path, help="Paths to block_*.tar.zst files")
    parser.add_argument("--check-triples", action="store_true", help="Also verify (step_id, family, statement) triples")
    args = parser.parse_args()

    failed = False
    for tar_path in args.archives:
        tot, gcd_ok, gcd_bad, mod_ok, mod_bad, triple_bad = verify_archive(tar_path, check_triples=args.check_triples)
        print(
            f"{tar_path.name}\ttot={tot}\tgcd_ok={gcd_ok}\tgcd_bad={gcd_bad}"
            f"\tmod_ok={mod_ok}\tmod_bad={mod_bad}\ttriple_bad={triple_bad}"
        )
        if (gcd_ok + gcd_bad + mod_ok + mod_bad) == 0:
            print(f"ERROR: no arithmetic claims matched in {tar_path}", file=sys.stderr)
            failed = True
        if gcd_bad or mod_bad or triple_bad:
            failed = True
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
