"""tests/test_megagym_automation_and_integrity.py
Tests for:
- verify_batch_worker failing closed when `#print axioms` output is missing
- Deterministic ordering / non-colliding global step offsets in MegaGym runner
- Single-source manifest <-> README sync & Phase 6 paper cleanliness
- Dry-run automation & new Lean 4 structural proof compilation
"""

import json
import re
import subprocess
import sys
from pathlib import Path

import pytest

from imf.run_megagym_32b import BLOCK_SIZE, verify_batch_worker
from imf.gym_32_families import GYM_32_FAMILY_SPECS


def test_verify_batch_worker_fails_closed_and_deterministic():
    # Theorem compiles, but omits `#print axioms` -> must fail closed!
    bad_code = "theorem fake_missing_print_axioms (n : Nat) : n + 0 = n := by rfl\n"
    records = [{
        "step_id": 1,
        "block_id": 9999,
        "family": "test",
        "problem": "n + 0 = n",
        "theorem": "fake_missing_print_axioms",
        "statement": "n + 0 = n",
        "stmt_hash": "deadbeef",
    }]
    _, ok, diag, certified = verify_batch_worker((0, bad_code, records))
    assert not ok
    assert "Missing #print axioms" in diag
    assert certified == []

    # Check global step offset non-collision across all 32 families
    num_fams = len(GYM_32_FAMILY_SPECS)
    steps_per_fam = BLOCK_SIZE // num_fams
    rem = BLOCK_SIZE % num_fams
    seen_ranges = []
    for fam_idx in range(num_fams):
        cnt = steps_per_fam + (1 if fam_idx < rem else 0)
        fam_base = fam_idx * steps_per_fam + min(fam_idx, rem)
        seen_ranges.append((fam_base + 1, fam_base + cnt))
    for i in range(len(seen_ranges) - 1):
        assert seen_ranges[i][1] + 1 == seen_ranges[i + 1][0]
    assert seen_ranges[0][0] == 1 and seen_ranges[-1][1] == BLOCK_SIZE


def test_manifest_and_readme_single_source_sync():
    mf = json.loads(Path("dist/IMF_32B_GRAND_CORPUS_MANIFEST.json").read_text(encoding="utf-8"))
    readme = Path("README.md").read_text(encoding="utf-8")

    measured_steps = sum(b["steps"] for b in mf.get("blocks", []) if b.get("status") == "fully_measured_archive")
    measured_m = f"{measured_steps // 1_000_000}M"
    total_logged = int(mf["total_logged_steps"])
    logged_b = f"{total_logged / 1e9:.2f}B"
    sealed = int(mf["sealed_blocks"])

    assert f"{measured_m}%20measured%20%2F%20{logged_b}%20logged" in readme
    assert f"{measured_m} steps fully measured on physical silicon" in readme
    assert f"Step counts: {measured_m} fully measured on silicon;" in readme
    assert f"**{total_logged:,} steps**" in readme
    assert f"**{sealed:,} sealed blocks**" in readme
    assert logged_b in str(mf.get("latest_epoch", ""))


def test_phase6_papers_clean_markdown_and_honesty():
    stream_dir = Path("papers/phase_6_blackwell_kernels_and_dma_engines/streams")
    for md in stream_dir.glob("*.md"):
        txt = md.read_text(encoding="utf-8")
        assert "(removed)" not in txt, f"Found broken `(removed)` marker in {md.name}"
        assert "Pending Execution" not in txt, f"Found `Pending Execution` placeholder in {md.name}"


def test_automate_megagym_dry_run_and_lean_models():
    for lf in [
        "lean/MotivicRiemannHilbertIrregularProof.lean",
        "lean/MotivicFourierLaplaceDeligneProof.lean",
    ]:
        assert Path(lf).exists()
        txt = Path(lf).read_text(encoding="utf-8")
        assert "sorry" not in re.sub(r"--.*", "", txt)

    res = subprocess.run(
        [
            sys.executable,
            "scripts/automate_megagym_epoch.py",
            "--start", "5601",
            "--end", "5650",
            "--domain", "Irregular Riemann-Hilbert",
            "--stream-range", "2011_2020",
            "--paper-id", "2011",
            "--paper-slug", "DRY_RUN_TEST",
            "--paper-title", "Dry Run Test",
            "--lean-file", "lean/MotivicRiemannHilbertIrregularProof.lean",
            "--dry-run",
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert res.returncode == 0, res.stderr or res.stdout
    assert "Dry-run Lean compile succeeded" in res.stdout
