#!/usr/bin/env python3
"""
scripts/generate_release_checksums.py
Regenerate docs/thesis/CHECKSUMS.sha256 and docs/thesis/CHECKSUMS.sha512.

Two verifiers read these files and the rows have to satisfy both:

  * verify_monograph.yml runs `sha256sum -c CHECKSUMS.sha256` and
    `sha512sum -c CHECKSUMS.sha512` with the working directory set to
    docs/thesis, so each path is relative to docs/thesis;
  * scripts/verify_monograph_links.py:check_thesis_checksums parses every
    non-empty line as "<hash>  <path>" against docs/thesis, so a comment
    header counts as a malformed row and fails that job.

Hence: paths relative to docs/thesis, and no header lines.

Run this after any volume, PDF or EPUB rebuild. Nothing else rewrites these
files, so a rebuild that skips this step leaves stale digests behind and turns
both jobs red.
"""

from __future__ import annotations

import hashlib
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
THESIS = REPO_ROOT / "docs" / "thesis"

# The release set, relative to docs/thesis, in the order the rows are written.
# Listed literally rather than sorted at the end, so a regeneration reproduces
# the committed file exactly and leaves an empty diff.
PATTERNS = (
    "The_Sacred_Sanctum-Foundations_of_Sovereign_Intelligence_v01.md",
    "The_Sacred_Sanctum-Foundations_of_Sovereign_Intelligence_v01.pdf",
    "The_Sacred_Sanctum-Foundations_of_Sovereign_Intelligence_v02.md",
    "The_Sacred_Sanctum-Foundations_of_Sovereign_Intelligence_v02.pdf",
    "The_Sacred_Sanctum-Foundations_of_Sovereign_Intelligence_v03.md",
    "The_Sacred_Sanctum-Foundations_of_Sovereign_Intelligence_v03.pdf",
    "The_Sacred_Sanctum_LaTeX_Source.zip",
    "WORKED_EXAMPLES_VOL1.md",
    "WORKED_EXAMPLES_VOL2.md",
    "compiled/THE_SACRED_SANCTUM_VOLUME_I.md",
    "compiled/THE_SACRED_SANCTUM_VOLUME_II.md",
    "compiled/THE_SACRED_SANCTUM_VOLUME_III.md",
    "compiled/The_Sacred_Sanctum-Foundations_of_Sovereign_Intelligence_v01.md",
    "compiled/The_Sacred_Sanctum-Foundations_of_Sovereign_Intelligence_v01.pdf",
    "compiled/The_Sacred_Sanctum-Foundations_of_Sovereign_Intelligence_v02.md",
    "compiled/The_Sacred_Sanctum-Foundations_of_Sovereign_Intelligence_v02.pdf",
    "compiled/The_Sacred_Sanctum-Foundations_of_Sovereign_Intelligence_v03.md",
    "compiled/The_Sacred_Sanctum-Foundations_of_Sovereign_Intelligence_v03.pdf",
    "latex/volume_01.tex",
    "latex/volume_02.tex",
    "latex/volume_03.tex",
    "compiled/The_Sacred_Sanctum_v01.epub",
    "compiled/The_Sacred_Sanctum_v02.epub",
    "compiled/The_Sacred_Sanctum_v03.epub",
)

# A changed count means the release set moved. That is a decision, not a
# silent rewrite, so the script stops and prints what it found.
EXPECTED = 24


def digest(path: Path, alg: str) -> str:
    h = hashlib.new(alg)
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def collect() -> list[Path]:
    seen: dict[str, Path] = {}
    for name in PATTERNS:
        path = THESIS / name
        if path.is_file():
            seen.setdefault(name, path)
    return list(seen.values())


def main() -> int:
    files = collect()
    if len(files) != EXPECTED:
        print("expected %d release artifacts under docs/thesis, found %d:" % (EXPECTED, len(files)))
        for path in files:
            print("  " + path.relative_to(THESIS).as_posix())
        missing = [n for n in PATTERNS if n not in {p.relative_to(THESIS).as_posix() for p in files}]
        for name in missing:
            print("  missing: " + name)
        print("adjust PATTERNS and EXPECTED deliberately before regenerating")
        return 1

    for alg, name in (("sha256", "CHECKSUMS.sha256"), ("sha512", "CHECKSUMS.sha512")):
        rows = ["%s  %s" % (digest(p, alg), p.relative_to(THESIS).as_posix()) for p in files]
        (THESIS / name).write_text("\n".join(rows) + "\n", encoding="utf-8")
        print("[+] wrote docs/thesis/%s (%d rows)" % (name, len(rows)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
