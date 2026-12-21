#!/usr/bin/env python3
"""Verify that all Lean 4 proof paths and bare module filenames referenced in
monograph Markdown files (v01-v03 and volume_{1,2,3} chapters) resolve on disk."""
import re
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
THESIS_DIR = REPO_ROOT / "docs" / "thesis"

VOLUMES = sorted(THESIS_DIR.glob("The_Sacred_Sanctum-Foundations_of_Sovereign_Intelligence_v*.md"))
CHAPTERS = sorted(
    p for v in ("volume_1_dimensional_spaces", "volume_2_higher_dimensional_spaces", "volume_3_transfinite_ultra_dimensional_spaces")
    for p in (THESIS_DIR / v).glob("chapter_*.md")
)
TARGETS = VOLUMES + CHAPTERS

# Redirects for frozen checksum-pinned v01/v02 manuscripts and pre-cleanup `lean_pilot/Pilot/`
# paths whose byte-identical modules live under `docs/thesis/volume_{1,2,3}_*/proofs/` or
# `lean/BasicMatrixLemmas.lean`. (Deleted overclaims with no surviving module, such as
# `Pilot/ChromaticTower.lean`, are intentionally excluded so any citation fails closed.)
REDIRECTS = {
    # Frozen template collapse redirects (v01, v02)
    "lean/SymplecticPhaseVolumeProof.lean": "lean/BasicMatrixLemmas.lean",
    "lean/OrthoplexVolumeConservationProof.lean": "lean/BasicMatrixLemmas.lean",
    # Eight surviving `lean_pilot/Pilot/*` and `Pilot/*` modules -> ThesisVol1-3
    "lean_pilot/Pilot/HodgeStarDuality.lean": "docs/thesis/volume_1_dimensional_spaces/proofs/HodgeStarDuality.lean",
    "Pilot/HodgeStarDuality.lean": "docs/thesis/volume_1_dimensional_spaces/proofs/HodgeStarDuality.lean",
    "lean_pilot/Pilot/LieRollingCacheStability.lean": "docs/thesis/volume_1_dimensional_spaces/proofs/LieRollingCacheStability.lean",
    "Pilot/LieRollingCacheStability.lean": "docs/thesis/volume_1_dimensional_spaces/proofs/LieRollingCacheStability.lean",
    # ASCII box-width truncation of LieRollingCacheStability.lean in Vol 1 Ch 7 line 29
    "lean_pilot/Pilot/LieRollingCache.lean": "docs/thesis/volume_1_dimensional_spaces/proofs/LieRollingCacheStability.lean",
    "lean_pilot/Pilot/PolytopeSparsity.lean": "docs/thesis/volume_2_higher_dimensional_spaces/proofs/PolytopeSparsity.lean",
    "Pilot/PolytopeSparsity.lean": "docs/thesis/volume_2_higher_dimensional_spaces/proofs/PolytopeSparsity.lean",
    "lean_pilot/Pilot/VoevodskyMotivicCohomology.lean": "docs/thesis/volume_3_transfinite_ultra_dimensional_spaces/proofs/VoevodskyMotivicCohomology.lean",
    "Pilot/VoevodskyMotivicCohomology.lean": "docs/thesis/volume_3_transfinite_ultra_dimensional_spaces/proofs/VoevodskyMotivicCohomology.lean",
    "lean_pilot/Pilot/MotivicBP.lean": "docs/thesis/volume_3_transfinite_ultra_dimensional_spaces/proofs/MotivicBP.lean",
    "Pilot/MotivicBP.lean": "docs/thesis/volume_3_transfinite_ultra_dimensional_spaces/proofs/MotivicBP.lean",
    "lean_pilot/Pilot/MotivicNilpotence.lean": "docs/thesis/volume_3_transfinite_ultra_dimensional_spaces/proofs/MotivicNilpotence.lean",
    "Pilot/MotivicNilpotence.lean": "docs/thesis/volume_3_transfinite_ultra_dimensional_spaces/proofs/MotivicNilpotence.lean",
    "lean_pilot/Pilot/MotivicGrossHopkins.lean": "docs/thesis/volume_3_transfinite_ultra_dimensional_spaces/proofs/MotivicGrossHopkins.lean",
    "Pilot/MotivicGrossHopkins.lean": "docs/thesis/volume_3_transfinite_ultra_dimensional_spaces/proofs/MotivicGrossHopkins.lean",
    "lean_pilot/Pilot/MotivicGoerssHopkins.lean": "docs/thesis/volume_3_transfinite_ultra_dimensional_spaces/proofs/MotivicGoerssHopkins.lean",
    "Pilot/MotivicGoerssHopkins.lean": "docs/thesis/volume_3_transfinite_ultra_dimensional_spaces/proofs/MotivicGoerssHopkins.lean",
    "lean_pilot/Pilot/MotivicSmashProduct.lean": "docs/thesis/volume_3_transfinite_ultra_dimensional_spaces/proofs/MotivicSmashProduct.lean",
    "Pilot/MotivicSmashProduct.lean": "docs/thesis/volume_3_transfinite_ultra_dimensional_spaces/proofs/MotivicSmashProduct.lean",
}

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
        # Relative to the volume directory or discoverable by stem under thesis proofs
        cand_local = doc_path.parent / norm
        if cand_local.exists():
            return cand_local
        stem_name = Path(norm).name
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
    sys.exit(1)

print(
    f"[PASS] Monograph cross-reference check: {checked} Lean reference(s) "
    f"(lean/, volume_*/proofs/, Pilot/ redirects, and bare .lean names) verified across {len(TARGETS)} files."
)
