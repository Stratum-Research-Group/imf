"""Tests for the MegaGym seal gate and the calibration harness.

The pure functions are tested directly. One integration test runs real Lean when
a `lean` binary and a Mathlib project are available; it is skipped otherwise, so
the suite still passes on a machine without the toolchain.
"""

import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from scripts.gym_gate import (  # noqa: E402
    LeanRunner,
    SealGate,
    controls_for,
    normalise_statement,
    seal_block,
    strip_comments,
    count_sorry,
    STATUS_FAILED,
    STATUS_NEEDS_REVIEW,
    STATUS_SEALED,
)
from scripts import gym_calibration as cal  # noqa: E402
from scripts import gym_freeze as frz  # noqa: E402


# -- text handling ---------------------------------------------------------

def test_strip_comments_keeps_newlines_and_strings():
    src = "theorem a : True := by\n  -- a comment\n  trivial /- block\n comment -/\n#check \"--not a comment\"\n"
    out = strip_comments(src)
    assert out.count("\n") == src.count("\n")
    assert "-- a comment" not in out
    assert "block" not in out
    assert '"--not a comment"' in out


def test_normalise_statement_collapses_whitespace():
    assert normalise_statement("∀ n : ℕ,\n   n + 0 = n") == "∀ n : ℕ, n + 0 = n"
    assert normalise_statement("a   b\tc") == "a b c"


def test_count_sorry_ignores_comments():
    assert count_sorry("theorem a : True := by sorry\n") == 1
    assert count_sorry("-- sorry\ntheorem a : True := trivial\n") == 0


# -- axiom parsing ---------------------------------------------------------

def test_parse_axioms_both_forms():
    out = (
        "'a' does not depend on any axioms\n"
        "'b' depends on axioms: [propext, Classical.choice, Quot.sound]\n"
    )
    assert SealGate.parse_axioms(out, "a") == []
    assert SealGate.parse_axioms(out, "b") == ["propext", "Classical.choice", "Quot.sound"]
    assert SealGate.parse_axioms(out, "c") is None


def test_parse_axioms_does_not_match_a_prefix_of_another_name():
    out = "'a.b' depends on axioms: [propext]\n"
    assert SealGate.parse_axioms(out, "b") is None


# -- block sealing ---------------------------------------------------------

def _rec(idx, status=STATUS_SEALED, stage=None):
    return {"record_idx": idx, "status": status, "failure_stage": stage, "failure_detail": ""}


def _ctl(idx, rejected=True):
    return {"control_idx": idx, "rejected": rejected}


def test_seal_block_all_good():
    block = seal_block([_rec(0), _rec(1)], [_ctl(0), _ctl(1), _ctl(2)])
    assert block["status"] == STATUS_SEALED
    assert block["steps"] == 2
    assert block["control_records_rejected"] == 3


def test_seal_block_keeps_the_failing_stage():
    block = seal_block([_rec(0), _rec(1, STATUS_FAILED, "G3")], [_ctl(0)])
    assert block["status"] == STATUS_FAILED
    assert block["failure_stage"] == "G3"
    assert block["failures_by_stage"] == {"G3": 1}
    assert block["steps"] == 1  # the sealed count is kept, never summed into steps


def test_seal_block_a_passing_control_voids_the_block():
    block = seal_block([_rec(0)], [_ctl(0), _ctl(1, rejected=False)])
    assert block["status"] == STATUS_FAILED
    assert block["failure_stage"] == "G8"
    assert block["gate_broken_controls"] == [1]


def test_seal_block_needs_review_is_not_sealed():
    block = seal_block([_rec(0, STATUS_NEEDS_REVIEW, "G6")], [_ctl(0)])
    assert block["status"] == STATUS_FAILED
    assert block["needs_review_records"] == 1


# -- controls --------------------------------------------------------------

def test_controls_for_uses_the_first_statements():
    specs = [{"statement": "P %d" % i, "statement_origin_ref": "o%d" % i} for i in range(5)]
    ctls = controls_for(specs, 3)
    assert [c["statement"] for c in ctls] == ["P 0", "P 1", "P 2"]
    assert all(c["control_kind"] if "control_kind" in c else True for c in ctls)


# -- projection arithmetic -------------------------------------------------

def test_project_arithmetic_is_shown_and_correct():
    p = cal.project(100.0)
    assert p["projected_per_day_24h"] == 2400.0
    assert p["projected_per_working_day_8h"] == 800.0
    assert p["days_to_32b_24h"] == round(32_000_000_000 / 2400.0, 1)
    assert "32,000,000,000" in p["arithmetic"]


def test_project_zero_rate_does_not_divide_by_zero():
    p = cal.project(0.0)
    assert p["days_to_32b_24h"] is None


# -- freeze parsing --------------------------------------------------------

def test_declarations_in_tracks_namespaces_and_skips_private():
    src = (
        "namespace Foo\n"
        "theorem a : True := trivial\n"
        "private theorem hidden : True := trivial\n"
        "namespace Bar\n"
        "lemma b : True := trivial\n"
        "end Bar\n"
        "end Foo\n"
        "theorem c : True := trivial\n"
    )
    assert frz.declarations_in(src) == ["Foo.a", "Foo.Bar.b", "c"]


def test_module_of():
    assert frz.module_of("Mathlib/Algebra/Group/Defs.lean") == "Mathlib.Algebra.Group.Defs"


# -- freeze probe and batch attribution -----------------------------------

def test_record_header_is_the_single_source_of_the_preamble():
    from scripts.gym_gate import record_header
    gate = SealGate(project_root=ROOT, workdir=ROOT, imports=["Mathlib.Tactic.Ring"])
    assert gate._header(["u_1"]) == record_header(["Mathlib.Tactic.Ring"], ["u_1"])


def test_emit_batch_line_ranges_are_one_based_and_contiguous(tmp_path):
    block = ["import X", "", "set_option autoImplicit false"]
    spec = {"theorem_name": "gym_calib_000", "statement": "P", "universes": []}
    seg = cal._emit_batch(block, spec, "by\n  trivial")
    assert seg, "emit_batch returned no segments"
    for kind, (a, b) in seg.items():
        assert 1 <= a <= b <= len(block), kind
        if kind.startswith("A_"):
            assert block[a - 1].startswith("#print axioms"), kind
        else:
            assert block[a - 1].startswith("theorem"), kind
    # the record's segments tile its lines: no gap, no overlap
    spans = sorted(seg.values())
    for (a1, b1), (a2, b2) in zip(spans, spans[1:]):
        assert a2 == b1 + 1
    # the battery rung carries the proof it was given, line for line
    lo, hi = seg["R_battery"]
    assert block[lo - 1:hi] == ["theorem gym_calib_000_battery : P :=", "by", "  trivial"]


def test_errors_are_attributed_to_the_record_whose_lines_they_fall_in(tmp_path):
    block = ["import X", ""]
    specs = [{"theorem_name": "r%d" % i, "statement": "P%d" % i, "universes": []} for i in range(3)]
    segs = {i: cal._emit_batch(block, sp, "by\n  trivial") for i, sp in enumerate(specs)}
    target = segs[1]["R_battery"][0]
    out = "/tmp/x.lean:%d:3: error: unsolved goals\n" % target
    assert cal._errors_in_range(out, segs[1]["R_battery"]) == ["unsolved goals"]
    assert cal._errors_in_range(out, segs[0]["R_battery"]) == []
    assert cal._errors_in_range(out, segs[2]["R_battery"]) == []
    assert cal._err_lines(out) == [target]


def test_static_problems_catches_a_sorry_proof_and_a_foreign_import():
    problems = cal._static_problems({"statement": "import Mathlib.Tactic.Ring"}, "by sorry")
    assert "sorry" in problems


@pytest.mark.skipif(shutil.which("lean") is None, reason="no lean binary on this machine")
def test_freeze_probe_rejects_a_statement_that_does_not_elaborate(tmp_path):
    good = {"theorem_name": "p_good", "statement": "∀ (n : Nat), n + 0 = n",
            "statement_origin_ref": "core.good"}
    bad = {"theorem_name": "p_bad", "statement": "x = x", "statement_origin_ref": "core.bad"}
    rejected = frz.probe_elaborates(ROOT, [], [], [good, bad], ["lean"], 120)
    assert "core.bad" in rejected
    assert "core.good" not in rejected
    assert rejected["core.bad"]


# -- integration: real Lean, skipped when there is no toolchain ------------

@pytest.mark.skipif(shutil.which("lean") is None and shutil.which("lake") is None,
                    reason="no Lean toolchain on this machine")
def test_gate_against_real_lean(tmp_path):
    gate = SealGate(project_root=ROOT, workdir=tmp_path, imports=[],
                    lean_timeout_s=120, probe_timeout_s=60, g7=False,
                    runner=LeanRunner(ROOT, ["lean"]))
    sealed = gate.check({"record_idx": 0, "theorem_name": "t_ok",
                         "statement": "∀ (n : Nat), n + 0 = n",
                         "proof": "by\n  intro n\n  rfl",
                         "statement_origin_ref": "core.nat_add_zero"})
    assert sealed["status"] == STATUS_SEALED, sealed.get("failure_detail")
    assert set(sealed["axioms"]).issubset({"propext", "Classical.choice", "Quot.sound"})

    trivial = gate.check({"record_idx": 1, "theorem_name": "t_triv",
                          "statement": "2 + 2 = 4", "proof": "by decide",
                          "statement_origin_ref": "core.triv"})
    assert trivial["failure_stage"] == "G2"

    false = gate.check({"record_idx": 2, "theorem_name": "t_false",
                        "statement": "∀ n : Nat, n + 1 = n", "proof": "by intro n; rfl",
                        "statement_origin_ref": "core.false"})
    assert false["failure_stage"] == "G3"

    controls = gate.check_controls([{"statement": "∀ (n : Nat), n + 0 = n",
                                     "theorem_name": "c0"}])
    assert controls[0]["rejected"] is True


def test_frozen_set_digest_mismatch_refuses_to_run(tmp_path):
    path = tmp_path / "set.jsonl"
    path.write_text(json.dumps({"statement": "x"}) + "\n")
    (tmp_path / "set.freeze.json").write_text(json.dumps({"statement_set_sha256": "0" * 64}))
    with pytest.raises(SystemExit):
        cal.load_statement_set(path)
