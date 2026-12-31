#!/usr/bin/env python3
"""Verify that:
  1. All Lean 4 proof paths and bare `.lean` filenames referenced in monograph Markdown
     files (v01-v03 and volume_{1,2,3} chapters) resolve on disk via PROOF_PATH_REDIRECTS.md.
  2. Section 4 of Volume III Chapter 7 (`## 4. The N Certified Mathlib Modules`, and its
     `v03.md` mirror) matches the deterministic table generated directly from `lakefile.lean`
     roots (131 live modules, 0 phantom stems, 0 redirect-bridged retired names, 0 stale
     "83 modules" / `lean_pilot/Pilot/` strings). Pass `--write-ch7` to regenerate Section 4
     and synchronize the module counts in Chapter 7 and `v03.md`.
  3. Every module row in `docs/thesis/proofs/LEAN4_KERNEL_AXIOM_VERIFICATION_REPORT.md`
     corresponds 1-for-1 to a live `lakefile.lean` root module on disk (0 stale retired modules).
  4. All 21 rows in `docs/thesis/CHECKSUMS.sha256` and `docs/thesis/CHECKSUMS.sha512` match
     without any file exclusions (checked directly on disk, or against the committed git index
     blob `--index-checksums` when a developer has unstaged local working-tree edits)."""
import argparse
import hashlib
import re
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
THESIS_DIR = REPO_ROOT / "docs" / "thesis"
REDIRECT_DOC = THESIS_DIR / "PROOF_PATH_REDIRECTS.md"
AXIOM_REPORT_DOC = THESIS_DIR / "proofs" / "LEAN4_KERNEL_AXIOM_VERIFICATION_REPORT.md"
CH7_DOC = (
    THESIS_DIR
    / "volume_3_transfinite_ultra_dimensional_spaces"
    / "chapter_07_deductive_megagym_one_billion_certified_proof_steps.md"
)
V03_DOC = THESIS_DIR / "The_Sacred_Sanctum-Foundations_of_Sovereign_Intelligence_v03.md"

VOLUMES = sorted(THESIS_DIR.glob("The_Sacred_Sanctum-Foundations_of_Sovereign_Intelligence_v*.md"))
CHAPTERS = sorted(
    p
    for v in (
        "volume_1_dimensional_spaces",
        "volume_2_higher_dimensional_spaces",
        "volume_3_transfinite_ultra_dimensional_spaces",
    )
    for p in (THESIS_DIR / v).glob("chapter_*.md")
)
TARGETS = VOLUMES + CHAPTERS

ROW_RE = re.compile(r"^\|\s*`([^`]+)`\s*\|\s*`([^`]+)`\s*\|")
LIB_BLOCK_RE = re.compile(
    r'lean_lib\s+«([^»]+)»\s+where\s+srcDir\s*:=\s*"([^"]+)"\s+roots\s*:=\s*#\[(.*?)\]',
    flags=re.DOTALL,
)


def parse_lakefile_libraries() -> list[tuple[str, str, list[str]]]:
    lake_txt = (REPO_ROOT / "lakefile.lean").read_text(encoding="utf-8")
    libs: list[tuple[str, str, list[str]]] = []
    for m in LIB_BLOCK_RE.finditer(lake_txt):
        lib_name, src_dir, roots_raw = m.group(1), m.group(2), m.group(3)
        roots = re.findall(r"`([A-Za-z0-9_.]+)", roots_raw)
        libs.append((lib_name, src_dir, roots))
    if not libs:
        print("[FAIL] lakefile.lean: parsed 0 lean_lib declarations")
        sys.exit(1)
    return libs


def live_lakefile_root_map() -> dict[str, Path]:
    """Map every `lakefile.lean` root identifier to its exact `.lean` source file on disk."""
    root_map: dict[str, Path] = {}
    for lib_name, src_dir, roots in parse_lakefile_libraries():
        base = REPO_ROOT / src_dir
        for r in roots:
            rel_path = Path(*r.split(".")).with_suffix(".lean")
            full_path = base / rel_path
            if not full_path.is_file():
                print(f"[FAIL] lakefile.lean ({lib_name}): root `{r} missing at {full_path}")
                sys.exit(1)
            if r in root_map and root_map[r] != full_path:
                print(f"[FAIL] lakefile.lean: duplicate root `{r} across libraries")
                sys.exit(1)
            root_map[r] = full_path
    return root_map


def build_ch7_section4_markdown() -> tuple[str, int, dict[str, list[str]]]:
    """ deterministically build Section 4 (`## 4. The N Certified Mathlib Modules`) from `lakefile.lean`."""
    libs = {lib_name: (src_dir, sorted(roots)) for lib_name, src_dir, roots in parse_lakefile_libraries()}
    imf_all = libs["IMF"][1]
    imf_core = [r for r in imf_all if not r.startswith("IMF.")]
    imf_specs = [r for r in imf_all if r.startswith("IMF.")]
    vol1 = libs["ThesisVol1"][1]
    vol2 = libs["ThesisVol2"][1]
    vol3 = libs["ThesisVol3"][1]
    vol4_and_proofs = sorted(libs["ThesisVol4"][1] + libs["ProofsIMF"][1])

    grouped = {
        "imf_core": imf_core,
        "imf_specs": imf_specs,
        "vol1": vol1,
        "vol2": vol2,
        "vol3": vol3,
        "vol4_and_proofs": vol4_and_proofs,
    }
    total = sum(len(v) for v in grouped.values())

    rows = [
        (
            f"**Core Algebra, Rings, Groups & Complexity (`lean/`, {len(imf_core)})**",
            imf_core,
            "Elementary matrix and bilinear-form lemmas, Cayley orthogonal maps, chain and homological complexes, character orthogonality, Chevalley-Warning, Clifford representations, Frobenius kernels, Hilbert Nullstellensatz, Hodge index, Jordan-Hölder, Leech packing bounds, Maschke, Nakayama, Schur, Sylow, Wedderburn-Artin, Zariski main theorem, and Boolean circuit complexity decompositions.",
        ),
        (
            f"**IMF Architecture, Polytope & Clutch Specs (`lean/IMF/`, {len(imf_specs)})**",
            imf_specs,
            "70B and NextGen architecture invariants, cognitive flow, contraction-mapping and EMA convexity bounds, ETH uncrossing, Gosset $E_8$ and honeycomb lattices, hardware fused dequantization, `.imf` binary format bounds, nested hypercube and Russian-doll cross-polytope geometry, orthogonal clutch maps, Polydecakon (14D) and Polydokon specs, and speculative acceptance arithmetic.",
        ),
        (
            f"**Volume I — Dimensional, Symplectic & Matrix Proofs (`ThesisVol1`, {len(vol1)})**",
            vol1,
            "Anticommuting square-zero sums, Cayley orthogonal transforms, coadjoint and trace-pairing invariance, Grassmann exterior algebra, Hodge index core, idempotent complements, isometric involutions, Lie derivations, matrix commutator Jacobi identities, Poisson brackets and centralizers, skew-symmetric brackets, and symplectic bilinear/matrix closure.",
        ),
        (
            f"**Volume II — Reflection, $E_8$ Lattice & Ultrametric Proofs (`ThesisVol2`, {len(vol2)})**",
            vol2,
            "Hyperplane and affine reflection isometries, Gosset $E_8$ integer and half-integer root norm invariants in $\\mathbb{R}^8$, finite-group Lagrange order divisibility, multiplicative valuation finset products, skew-generator orthogonality, top-$k$ routing ratios, ultrametric strong triangle inequality, and Welch bound positivity.",
        ),
        (
            f"**Volume III — Pairing, Partition & Arithmetic Proofs (`ThesisVol3`, {len(vol3)})**",
            vol3,
            "Biadditive and symmetric group pairings, additive split-rank inequalities, binary set partitions, Catalan small-value maps, curve genus Euler and cover bounds, filtered subspace dimension bounds, graded degree thresholds, higher Chow bidegree offset arithmetic, mod-8 periodicity, consolidated $\\mathbb{N}/\\mathbb{Z}/\\mathbb{R}$ identities (`NatIntIdentityFacts`), simplicial truncation gaps, and torus Betti arithmetic.",
        ),
        (
            f"**Volume IV & Silicon/Projector Proofs (`ThesisVol4`, `ProofsIMF`, {len(vol4_and_proofs)})**",
            vol4_and_proofs,
            "Warp-lane bank-conflict-free stride-33 shared-memory indexing (`t < 32` injectivity mod 32), strict transitivity and minimum bounds, and idempotent projector $K$-theory class arithmetic (`KTheoryDBrane`).",
        ),
    ]

    lines = [
        f"## 4. The {total} Certified Mathlib Modules",
        "",
        f"The 28,000,000 generated step records are grounded in the {total} kernel-checked Lean 4 + Mathlib root modules declared in `lakefile.lean` (`lean/`, `docs/thesis/volume_1..4_*/proofs/`, and `proofs/lean/IMF/`). Below is the complete inventory grouped by Lake library:",
        "",
        "| Library & Scope | Modules | Core Mathematical Content |",
        "| :--- | :--- | :--- |",
    ]
    for label, mods, desc in rows:
        mod_str = ", ".join(f"`{m}`" for m in mods)
        lines.append(f"| {label} | {mod_str} | {desc} |")
    lines.extend(["", "---", ""])
    return "\n".join(lines), total, grouped


def sync_ch7_and_v03() -> int:
    """Regenerate Section 4 and update stale module counts in Chapter 7 and `v03.md`."""
    sec4_md, total, grouped = build_ch7_section4_markdown()
    vol3_count = len(grouped["vol3"])

    for doc in (CH7_DOC, V03_DOC):
        txt = doc.read_text(encoding="utf-8")
        # 1. Replace Section 4 block up to `## 5.`
        txt, n_sec = re.subn(
            r"## 4\. The \d+ Certified Mathlib Modules.*?(?=## 5\.)",
            lambda _m: sec4_md + "\n",
            txt,
            count=1,
            flags=re.DOTALL,
        )
        if n_sec != 1:
            print(f"[FAIL] Could not locate Section 4 heading in {doc}")
            return 1

        # 2. Replace Chapter 7's three remaining prose counts ("83" or prior count)
        txt = re.sub(
            r"complete inventory of \d+ certified Mathlib modules spanning [^\n.]+?\.",
            f"complete inventory of {total} certified Mathlib modules declared in `lakefile.lean` across algebra, lattice geometry, symplectic dynamics, and arithmetic.",
            txt,
        )
        txt = re.sub(
            r"3\. \*\*Reproducible Compilation\*\*: All \d+ modules compile deterministically via `lake build`",
            f"3. **Reproducible Compilation**: All {total} modules compile deterministically via `lake build`",
            txt,
        )
        txt = re.sub(
            r"At startup, once all \d+ Mathlib ASTs and shared libraries are loaded",
            f"At startup, once all {total} Mathlib ASTs and shared libraries are loaded",
            txt,
        )

        # 3. Volume III frontmatter & Appendix T updates (v03.md only)
        if doc == V03_DOC:
            txt = re.sub(
                r"\*\*Formally Verified Lean 4 Modules:\*\* \d+ modules,",
                f"**Formally Verified Lean 4 Modules:** {total} modules,",
                txt,
            )
            txt = re.sub(
                r"\(\d+ Mathlib-certified modules(?:; \d+ repository-wide Lake root modules)?\)\.",
                f"({vol3_count} Mathlib-certified modules; {total} repository-wide Lake root modules).",
                txt,
            )

        doc.write_text(txt, encoding="utf-8")
        print(f"[WRITE] Synchronized {total}-module Chapter 7 inventory in {doc.relative_to(REPO_ROOT)}")
    return 0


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
        if norm.startswith("IMF.") and norm.endswith(".lean"):
            sub = REPO_ROOT / "lean" / "IMF" / norm[len("IMF.") :]
            if sub.exists():
                return sub
        return BARE_INDEX.get(norm)
    cand = REPO_ROOT / norm
    return cand if cand.exists() else None


def check_ch7_taxonomy_tables(missing: list[tuple[str, str]]) -> int:
    """Assert Vol 3 Ch 7 Section 4 (and v03.md mirror) matches `lakefile.lean` roots 1-for-1 with 0 stale 83 counts."""
    live_map = live_lakefile_root_map()
    live_roots = set(live_map.keys())
    expected_sec4, expected_total, grouped = build_ch7_section4_markdown()
    vol3_expected = len(grouped["vol3"])

    stale_patterns = [
        r"\b83 certified Mathlib modules\b",
        r"\bAll 83 modules\b",
        r"\b83 Certified Mathlib Modules\b",
        r"\b83 foundational modules\b",
        r"\b83 Mathlib ASTs\b",
        r"\b83 modules,\b",
        r"\(50 Mathlib-certified modules\)",
        r"in `lean_pilot/Pilot/`",
    ]

    total_stems = 0
    for doc in (CH7_DOC, V03_DOC):
        if not doc.is_file():
            missing.append((str(doc.relative_to(THESIS_DIR)), "<file missing>"))
            continue
        rel = str(doc.relative_to(THESIS_DIR))
        txt = doc.read_text(encoding="utf-8", errors="ignore")

        for pat in stale_patterns:
            if re.search(pat, txt):
                missing.append((rel, f"<stale count or path matching /{pat}/>"))

        m = re.search(rf"(## 4\. The {expected_total} Certified Mathlib Modules.*?)(?=## 5\.)", txt, flags=re.DOTALL)
        if not m:
            missing.append((rel, f"<missing or out-of-date heading '## 4. The {expected_total} Certified Mathlib Modules'>"))
            continue

        actual_block = m.group(1).strip()
        if actual_block != expected_sec4.strip():
            missing.append((rel, "<Ch 7 Section 4 block out of sync with build_ch7_section4_markdown(); run --write-ch7>"))

        doc_stems: list[str] = []
        for ln in actual_block.splitlines():
            if ln.strip().startswith("| **"):
                cols = [c.strip() for c in ln.strip("|").split("|")]
                if len(cols) >= 2:
                    for stem in re.findall(r"`([A-Za-z0-9_.]+)`", cols[1]):
                        doc_stems.append(stem)
                        total_stems += 1
                        if stem not in live_roots:
                            missing.append((rel, f"{stem} (Ch 7 table stem is not a live lakefile.lean root)"))

        if len(doc_stems) != len(set(doc_stems)):
            missing.append((rel, "<duplicate module stems in Ch 7 Section 4 table>"))
        for r in sorted(live_roots - set(doc_stems)):
            missing.append((rel, f"{r} (live lakefile.lean root omitted from Ch 7 Section 4 table)"))

        if doc == V03_DOC and (
            f"({vol3_expected} Lean 4 Mathlib modules; {expected_total} repository-wide Lake root modules)" not in txt
            and f"({vol3_expected} Mathlib-certified modules; {expected_total} repository-wide Lake root modules)." not in txt
        ):
            missing.append((rel, f"<Appendix T missing updated '({vol3_expected} Lean 4 Mathlib modules; {expected_total} repository-wide Lake root modules)'>"))

    return total_stems


def check_kernel_axiom_report(missing: list[tuple[str, str]]) -> int:
    """Assert every module listed in docs/thesis/proofs/LEAN4_KERNEL_AXIOM_VERIFICATION_REPORT.md is a live Lake root."""
    if not AXIOM_REPORT_DOC.is_file():
        missing.append(("proofs/LEAN4_KERNEL_AXIOM_VERIFICATION_REPORT.md", "<file missing>"))
        return 0
    live_roots = set(live_lakefile_root_map().keys())
    report_mods = []
    for ln in AXIOM_REPORT_DOC.read_text(encoding="utf-8").splitlines():
        s = ln.strip()
        if not s.startswith("| `"):
            continue
        m = re.match(r"^\|\s*`([^`]+)`\s*\|", s)
        if m:
            mod = m.group(1)
            report_mods.append(mod)
            if mod not in live_roots:
                missing.append(("proofs/LEAN4_KERNEL_AXIOM_VERIFICATION_REPORT.md", f"{mod} (not a live lakefile root)"))
    for r in sorted(live_roots - set(report_mods)):
        missing.append(("proofs/LEAN4_KERNEL_AXIOM_VERIFICATION_REPORT.md", f"{r} (live lakefile root missing from report)"))
    return len(report_mods)


def check_thesis_checksums(missing: list[tuple[str, str]], use_git_index: bool = False) -> int:
    """Verify every single row in CHECKSUMS.sha256 and CHECKSUMS.sha512 with zero file exclusions."""
    checked_rows = 0
    for fname, alg in (("CHECKSUMS.sha256", "sha256"), ("CHECKSUMS.sha512", "sha512")):
        cpath = THESIS_DIR / fname
        if not cpath.is_file():
            missing.append((fname, "<checksum file missing>"))
            continue
        blob_bytes = (
            subprocess.check_output(["git", "show", f":docs/thesis/{fname}"], cwd=REPO_ROOT)
            if use_git_index
            else cpath.read_bytes()
        )
        for lineno, ln in enumerate(blob_bytes.decode("utf-8").splitlines(), 1):
            if not ln.strip():
                continue
            parts = ln.split("  ", 1)
            if len(parts) != 2:
                missing.append((fname, f"<malformed row at line {lineno}>"))
                continue
            want, rel = parts[0].strip(), parts[1].strip()
            checked_rows += 1
            if use_git_index:
                try:
                    data = subprocess.check_output(["git", "show", f":docs/thesis/{rel}"], cwd=REPO_ROOT)
                except subprocess.CalledProcessError:
                    missing.append((fname, f"{rel} (missing from git index)"))
                    continue
            else:
                target = THESIS_DIR / rel
                if not target.is_file():
                    missing.append((fname, f"{rel} (file missing on disk)"))
                    continue
                data = target.read_bytes()
            got = hashlib.new(alg, data).hexdigest()
            if got != want:
                missing.append((fname, f"{rel} ({alg} mismatch: expected {want[:12]}..., got {got[:12]}...)"))
    return checked_rows


def main() -> int:
    ap = argparse.ArgumentParser(description="Verify monograph Lean cross-references and Vol 3 Ch 7 root parity.")
    ap.add_argument("--write-ch7", action="store_true", help="Regenerate Vol 3 Ch 7 Section 4 and counts from lakefile.lean.")
    ap.add_argument(
        "--index-checksums",
        action="store_true",
        help="Verify all 21 CHECKSUMS.sha256/.sha512 rows against git index blobs (:docs/thesis/...) with zero exclusions.",
    )
    args = ap.parse_args()

    if args.write_ch7:
        rc = sync_ch7_and_v03()
        if rc != 0:
            return rc

    missing: list[tuple[str, str]] = []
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

    ch7_checked = check_ch7_taxonomy_tables(missing)
    report_checked = check_kernel_axiom_report(missing)
    checksum_rows = check_thesis_checksums(missing, use_git_index=args.index_checksums)

    if missing:
        for doc_rel, ref in missing:
            print(f"[FAIL] {doc_rel}: missing or stale referenced Lean module / digest {ref}")
        return 1

    print(
        f"[PASS] Monograph cross-reference & checksum check: {checked} .lean reference(s), "
        f"{ch7_checked} Ch 7 live-root stem(s) (2 x {ch7_checked // 2}), {report_checked} axiom-report module(s), "
        f"and {checksum_rows} checksum row(s) (2 x {checksum_rows // 2}, 0 exclusions) "
        f"verified against {len(REDIRECTS)} PROOF_PATH_REDIRECTS.md entries across {len(TARGETS)} files."
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
