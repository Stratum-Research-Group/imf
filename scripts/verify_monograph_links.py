#!/usr/bin/env python3
"""Verify that all Lean 4 proof paths and bare module filenames referenced in
monograph Markdown files (v01-v03 and volume_{1,2,3} chapters) resolve on disk,
using the reader-visible redirect table in docs/thesis/PROOF_PATH_REDIRECTS.md."""
import re
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
THESIS_DIR = REPO_ROOT / "docs" / "thesis"
REDIRECT_DOC = THESIS_DIR / "PROOF_PATH_REDIRECTS.md"

VOLUMES = sorted(THESIS_DIR.glob("The_Sacred_Sanctum-Foundations_of_Sovereign_Intelligence_v*.md"))
CHAPTERS = sorted(
    p for v in ("volume_1_dimensional_spaces", "volume_2_higher_dimensional_spaces", "volume_3_transfinite_ultra_dimensional_spaces")
    for p in (THESIS_DIR / v).glob("chapter_*.md")
)
TARGETS = VOLUMES + CHAPTERS

ROW_RE = re.compile(r"^\|\s*`([^`]+)`\s*\|\s*`([^`]+)`\s*\|")


def load_redirects(doc_path: Path) -> dict[str, str]:
    if not doc_path.is_file():
        print(f"[FAIL] Missing reader-visible redirect table: {doc_path}")
        sys.exit(1)
    redirects: dict[str, str] = {}
    bad_targets: list[tuple[str, str]] = []
    for lineno, line in enumerate(doc_path.read_text(encoding="utf-8").splitlines(), 1):
        m = ROW_RE.match(line.strip())
        if not m:
            continue
        src, dst = m.group(1).strip(), m.group(2).strip()
        if src in redirects and redirects[src] != dst:
            print(f"[FAIL] {doc_path.name}:{lineno}: conflicting redirect for {src}")
            sys.exit(1)
        redirects[src] = dst
        if not (REPO_ROOT / dst).is_file():
            bad_targets.append((src, dst))
    if not redirects:
        print(f"[FAIL] {doc_path} parsed 0 redirect entries")
        sys.exit(1)
    if bad_targets:
        for src, dst in bad_targets:
            print(f"[FAIL] {doc_path.name}: redirect {src} -> {dst} points to non-existent file")
        sys.exit(1)
    return redirects


REDIRECTS = load_redirects(REDIRECT_DOC)

# Index bare `<Module>.lean` filenames across `lean/`, `docs/thesis/volume_*/proofs/`, and `proofs/lean/IMF/`
BARE_INDEX: dict[str, Path] = {}
for search_dir in (
    REPO_ROOT / "lean",
    THESIS_DIR / "volume_1_dimensional_spaces" / "proofs",
    THESIS_DIR / "volume_2_higher_dimensional_spaces" / "proofs",
    THESIS_DIR / "volume_3_transfinite_ultra_dimensional_spaces" / "proofs",
    THESIS_DIR / "volume_4_memory_in_silicon" / "proofs",
    REPO_ROOT / "proofs" / "lean" / "IMF",
):
    if search_dir.exists():
        for lf in sorted(search_dir.rglob("*.lean")):
            BARE_INDEX.setdefault(lf.name, lf)

# Match either:
#   (1) path-qualified `*.lean` tokens anywhere (`lean/...`, `Pilot/...`, `volume_*/proofs/...`, `../../...`), or
#   (2) bare `<Module>.lean` tokens enclosed in Markdown code backticks (`` `Foo.lean` ``) or link parens (`(Foo.lean)`),
# so incidental unquoted prose words ending in `.lean` do not trigger false CI failures.
LEAN_REF_RE = re.compile(
    r"(?:\.\./)+[A-Za-z0-9_.\-*/]+\.lean"
    r"|[A-Za-z0-9_.\-*]+(?:/[A-Za-z0-9_.\-*]+)+\.lean"
    r"|(?<=[`(])[A-Za-z0-9_.\-*]+\.lean(?=[`),:\s])"
)


def resolve_lean_ref(doc_path: Path, raw_ref: str) -> Path | None:
    norm = re.sub(r"^(?:\.\./)+", "", raw_ref)
    norm = REDIRECTS.get(norm, norm)

    if norm.startswith(("lean/", "docs/thesis/", "proofs/lean/")):
        cand = REPO_ROOT / norm
        return cand if cand.exists() else None
    if norm.startswith("volume_"):
        cand = THESIS_DIR / norm
        return cand if cand.exists() else None
    if norm.startswith("proofs/"):
        cand_local = doc_path.parent / norm
        if cand_local.exists():
            return cand_local
        stem_name = Path(norm).name
        redirected_bare = REDIRECTS.get(stem_name)
        if redirected_bare and (REPO_ROOT / redirected_bare).exists():
            return REPO_ROOT / redirected_bare
        for vdir in sorted(THESIS_DIR.glob("volume_*/proofs")):
            if (vdir / stem_name).exists():
                return vdir / stem_name
        return None
    if "/" not in norm:
        if norm == "lakefile.lean":
            cand = REPO_ROOT / "lakefile.lean"
            return cand if cand.exists() else None
        return BARE_INDEX.get(norm)
    # Any unhandled prefix (e.g. an unmapped `Pilot/...` or `lean_pilot/...` path) fails closed
    cand = REPO_ROOT / norm
    return cand if cand.exists() else None


def main() -> int:
    missing = []
    checked = 0

    for doc in TARGETS:
        text = doc.read_text(encoding="utf-8", errors="ignore")
        for raw in LEAN_REF_RE.findall(text):
            if "*" in raw:
                continue
            checked += 1
            resolved = resolve_lean_ref(doc, raw)
            if resolved is None:
                missing.append((str(doc.relative_to(THESIS_DIR)), raw))

    if missing:
        for doc_rel, ref in missing:
            print(f"[FAIL] {doc_rel}: missing referenced Lean file {ref}")
        return 1

    print(
        f"[PASS] Monograph cross-reference check: {checked} Lean reference(s) "
        f"(lean/, volume_*/proofs/, {len(REDIRECTS)} PROOF_PATH_REDIRECTS.md entries, and bare .lean names) "
        f"verified across {len(TARGETS)} files."
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
