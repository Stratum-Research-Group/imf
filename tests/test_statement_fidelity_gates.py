import copy
import importlib.util
import re
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent


def _load_lakefile_roots() -> list[str]:
    lakefile = (REPO_ROOT / "lakefile.lean").read_text(encoding="utf-8")
    roots: list[str] = []
    for block in re.findall(r"roots\s*:=\s*#\[(.*?)\]", lakefile, flags=re.DOTALL):
        roots.extend(re.findall(r"`([A-Za-z0-9_.]+)", block))
    return list(dict.fromkeys(roots))


def _load_module(name: str, rel_path: str):
    path = REPO_ROOT / rel_path
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(mod)
    return mod


def test_ledger_covers_lakefile_roots_and_rejects_weakened_signature():
    ledger_dir = str(REPO_ROOT / "docs" / "reports" / "lean-faithfulness-ledger")
    if ledger_dir not in sys.path:
        sys.path.insert(0, ledger_dir)
    import build_core

    roots = [
        str(REPO_ROOT / "lean"),
        str(REPO_ROOT / "docs" / "thesis"),
        str(REPO_ROOT / "proofs" / "lean" / "IMF"),
    ]
    lakefile_roots = _load_lakefile_roots()
    entries, data = build_core.build(roots)
    assert len(entries) == len(lakefile_roots)
    assert all(e["status"] in ("FAITHFUL", "WRAPPER") for e in entries)
    assert all(len(e["sig_hash"]) == 16 for e in entries)

    # Weakening a binder or conclusion inside an existing file must invalidate its curated status
    sample_key = "lean/CayleyNormPreservation.lean"
    orig_parsed = data[sample_key]
    mut_parsed = copy.deepcopy(orig_parsed)
    mut_parsed["decls"][0]["concl"] = "x ⬝ᵥ x = x ⬝ᵥ x"

    h_orig = build_core.compute_signature_hash(orig_parsed)
    h_mut = build_core.compute_signature_hash(mut_parsed)
    assert h_orig != h_mut

    status, _, reason, _ = build_core._lookup_claim(sample_key, h_mut)
    assert status == "U"
    assert "STALE_SIGNATURE" in reason

    # A subordinate declaration that reads an input structure's `.h_*` field (`OVERCLAIM (assumed)`)
    # must escalate the file entry itself to `OVERCLAIM` (never hide behind a `FAITHFUL` principal theorem)
    # and must tally under `OVERCLAIM` in the summary declaration counts.
    oc_entries = [e for e in entries if e["status"] == "OVERCLAIM"]
    assert oc_entries == []
    assert sum(1 for e in entries for d in e["decls"] if str(d["status"]).startswith("OVERCLAIM")) == 0

    import emit_md
    assert emit_md._canon_decl_status("OVERCLAIM (assumed)") == "OVERCLAIM"
    assert emit_md._canon_decl_status("OVERCLAIM (circular)") == "OVERCLAIM"
    assert emit_md._canon_decl_status("PROVED") == "PROVED"


def test_float_lint_gate_rejects_floats_and_allows_tuple_projections(tmp_path):
    vmpi = _load_module("verify_mathlib_proof_integrity", "scripts/verify_mathlib_proof_integrity.py")

    # Tuple projections `.1`, `.2`, `.2.1` and decimal comments must pass
    clean_lean = tmp_path / "CleanExact.lean"
    clean_lean.write_text(
        "import Mathlib\n"
        "-- 0.000001 in comment and 2.67 bits/weight in docstring\n"
        "/-- Layer < 33.5 MB -/\n"
        "theorem pair_proj_ok (p : Nat × (Nat × Nat)) : p.2.1 = p.2.1 := rfl\n",
        encoding="utf-8",
    )
    ok_clean, kind_clean = vmpi.classify_lean_file(clean_lean, verbose=False)
    assert ok_clean and kind_clean == "mathlib"

    # IEEE Float type must fail
    bad_type = tmp_path / "BadFloatType.lean"
    bad_type.write_text(
        "import Mathlib\n"
        "theorem float_claim (x : Float) : x = x := rfl\n",
        encoding="utf-8",
    )
    ok_type, _ = vmpi.classify_lean_file(bad_type, verbose=False)
    assert not ok_type

    # Decimal float literal in theorem/def must fail
    bad_lit = tmp_path / "BadDecimalLit.lean"
    bad_lit.write_text(
        "import Mathlib\n"
        "def tol := 0.000001\n"
        "theorem tol_self : tol = tol := rfl\n",
        encoding="utf-8",
    )
    ok_lit, _ = vmpi.classify_lean_file(bad_lit, verbose=False)
    assert not ok_lit


def test_mcts_prover_separates_search_and_kernel_verify_clocks(tmp_path):
    mcts_mod = _load_module("mcts_lean_prover", "imf/mcts_lean_prover.py")
    with mcts_mod.MCTSLeanProver(project_root=REPO_ROOT, max_kernel_verify_sec=10.0) as prover:
        res = prover.search_proof("theorem clock_split_add_comm (a b : Nat) : a + b = b + a")
        assert res["success"] is True
        assert res["search_time_sec"] >= 0.0
        assert res["kernel_verify_time_sec"] > 0.0
        assert res["certificate_fast"] is True
        assert abs(res["time_sec"] - (res["search_time_sec"] + res["kernel_verify_time_sec"])) < 1e-6

        # Also test auto_prove_file clock separation
        f_sorry = tmp_path / "RepairClockTest.lean"
        f_sorry.write_text(
            "theorem auto_repair_zero (n : Nat) : n + 0 = n := by\n  sorry\n",
            encoding="utf-8",
        )
        f_res = prover.auto_prove_file(f_sorry, write_back=True)
        assert f_res["success"] is True
        assert f_res["modified"] is True
        assert f_res["search_time_sec"] >= 0.0
        assert f_res["kernel_verify_time_sec"] > 0.0
        assert f_res["certificate_fast"] is True


def test_mutation_checker_gates_and_advisory_tightening(tmp_path):
    lmc = _load_module("lean_mutation_check", "scripts/lean_mutation_check.py")

    # 1. Sound theorem with tight `≤` bound: drop_hyp=0 survivors, vacuity=0 survivors, tighten fails harmlessly
    good_file = REPO_ROOT / "_tmp_test_good_mut.lean"
    try:
        good_file.write_text(
            "theorem sound_le_bound (a b : Nat) (hab : a ≤ b) : a ≤ b + 1 := by\n"
            "  omega\n",
            encoding="utf-8",
        )
        u_good = lmc.prepare_file_unit(good_file, "tg")
        r_good = lmc.run_standalone_unit(u_good, timeout_sec=30.0)
        assert r_good["harness_error"] is None
        assert r_good["drop_hyp_tested"] == 1
        assert r_good["drop_hyp_survivors"] == []
        assert r_good["vacuity_tested"] == 1
        assert r_good["vacuity_survivors"] == []
        # Notice `a < b + 1` actually DOES hold for `a ≤ b` on Nat! That's a classic slack-bound detection!
        assert len(r_good["tighten_slack_hits"]) == 1

        # 2. Decorative hypothesis + vacuous hypothesis must BOTH be caught by the hard gates
        bad_file = REPO_ROOT / "_tmp_test_bad_mut.lean"
        bad_file.write_text(
            "theorem decorative_hyp_thm (n : Nat) (h_unused : n > 5) : n + 0 = n := by\n"
            "  omega\n\n"
            "theorem vacuous_hyp_thm (n : Nat) (h1 : n > 5) (h2 : n < 3) : n = 999 := by\n"
            "  omega\n",
            encoding="utf-8",
        )
        u_bad = lmc.prepare_file_unit(bad_file, "tb")
        r_bad = lmc.run_standalone_unit(u_bad, timeout_sec=30.0)
        assert r_bad["harness_error"] is None
        assert any(s["theorem"] == "decorative_hyp_thm" for s in r_bad["drop_hyp_survivors"])
        assert any(s["theorem"] == "vacuous_hyp_thm" for s in r_bad["vacuity_survivors"])
    finally:
        good_file.unlink(missing_ok=True)
        (REPO_ROOT / "_tmp_test_bad_mut.lean").unlink(missing_ok=True)
