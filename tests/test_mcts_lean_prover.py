"""Tests for Mathlib-aware MCTSLeanProver and verify_mathlib_proof_integrity --auto-prove."""

import subprocess
import sys
from pathlib import Path

from imf.mcts_lean_prover import MCTSLeanProver


def test_core_batched_search_proof():
    with MCTSLeanProver(timeout_sec=10.0) as prover:
        assert prover.use_persistent_server is True
        res = prover.search_proof("theorem add_comm_test (a b : Nat) : a + b = b + a")
        assert res["success"] is True
        assert res["tactics"] == ["omega"]
        assert res["iterations"] == 1
        # Verify second check reuses the persistent LSP server cleanly
        ok2, _ = prover.verify_lean("theorem mul_comm_test (a b : Nat) : a * b = b * a := by\n  exact Nat.mul_comm a b\n")
        assert ok2 is True


def test_mathlib_repair_sorry_in_source():
    prover = MCTSLeanProver(mathlib_timeout_sec=60.0)
    src = (
        "import Mathlib\n\n"
        "theorem real_sq_expand (x : ℝ) : (x + 1) ^ 2 = x ^ 2 + 2 * x + 1 := by\n"
        "  sorry\n"
    )
    ok, repaired, used = prover.repair_sorry_in_source(src)
    assert ok is True
    assert "sorry" not in repaired
    assert used == ["ring"]


def test_integrity_script_auto_prove_cli(tmp_path: Path):
    target = tmp_path / "SampleAutoProve.lean"
    target.write_text(
        "import Mathlib\n\n"
        "theorem linear_gap (x y : ℝ) (hx : x ≤ y) (hy : y ≤ x + 1) : x ≤ x + 1 := by\n"
        "  sorry\n",
        encoding="utf-8",
    )
    repo_root = Path(__file__).resolve().parent.parent
    res = subprocess.run(
        [
            sys.executable,
            str(repo_root / "scripts" / "verify_mathlib_proof_integrity.py"),
            "--auto-prove",
            str(target),
        ],
        capture_output=True,
        text=True,
        cwd=str(repo_root),
        timeout=240,
    )
    assert res.returncode == 0, res.stdout + "\n" + res.stderr
    updated = target.read_text(encoding="utf-8")
    assert "sorry" not in updated
    assert "[PASS]" in res.stdout


def test_mathlib_exact_question_premise_search():
    with MCTSLeanProver(mathlib_timeout_sec=60.0) as prover:
        # Matrix.trace_mul_comm is not closed by omega/ring/linarith, so exact? finds it
        src = (
            "import Mathlib\n\n"
            "theorem trace_comm_probe {n : ℕ} (A B : Matrix (Fin n) (Fin n) ℝ) :\n"
            "    Matrix.trace (A * B) = Matrix.trace (B * A) := by\n"
            "  __HOLE__\n"
        )
        suggested = prover.suggest_mathlib_tactic(src)
        assert suggested is not None
        assert "trace_mul_comm" in suggested


def test_ucb1_mcts_multistep_search():
    with MCTSLeanProver(max_depth=3, timeout_sec=10.0) as prover:
        # Neither `refine ⟨42, ?_⟩` nor `rfl` closes `∃ n : Nat, n = 42` in 1 step
        res = prover.search_proof(
            "theorem multistep_exists : ∃ n : Nat, n = 42",
            initial_tactics=["refine ⟨42, ?_⟩", "rfl"],
            max_iterations=10,
        )
        assert res["success"] is True
        assert res["tactics"] == ["refine ⟨42, ?_⟩", "rfl"]


def test_repair_sorry_twostep_fallback():
    with MCTSLeanProver(timeout_sec=10.0) as prover:
        src = (
            "theorem two_step_hole : ∀ n : Nat, n = n := by\n"
            "  sorry\n"
        )
        ok, repaired, used = prover.repair_sorry_in_source(src, tactics=["rfl"])
        assert ok is True
        assert "sorry" not in repaired
        assert len(used) == 1


def test_mathlib_twostep_repair_sorry():
    with MCTSLeanProver(mathlib_timeout_sec=60.0) as prover:
        src = (
            "import Mathlib\n\n"
            "theorem mathlib_two_step : ∀ x : ℝ, x + 0 = x := by\n"
            "  sorry\n"
        )
        ok, repaired, used = prover.repair_sorry_in_source(src, tactics=["simp"])
        assert ok is True
        assert "sorry" not in repaired
        assert len(used) == 1


def test_mathlib_simp_question_premise_search():
    with MCTSLeanProver(mathlib_timeout_sec=60.0) as prover:
        src = (
            "import Mathlib\n\n"
            "theorem simp_list_append (xs : List ℕ) : xs ++ [] = xs := by\n"
            "  __HOLE__\n"
        )
        suggested = prover.suggest_mathlib_tactic(src)
        assert suggested is not None


def test_persistent_server_didchange_stress():
    with MCTSLeanProver(mathlib_timeout_sec=60.0) as prover:
        for k in range(10):
            code = f"import Mathlib\n\ntheorem stress_k_{k} (x : ℝ) : x + {k} = {k} + x := by\n  ring\n"
            ok, msg = prover.verify_lean(code)
            assert ok is True, f"Failed at iteration {k}: {msg}"


def test_persistent_server_recovery_after_kill():
    with MCTSLeanProver(timeout_sec=10.0) as prover:
        ok1, _ = prover.verify_lean("theorem rec_1 (a : Nat) : a + 0 = a := by\n  omega\n")
        assert ok1 is True
        srv = prover._servers.get(False)
        assert srv is not None and srv._proc is not None
        srv._proc.kill()
        srv._proc.wait(timeout=2)
        ok2, _ = prover.verify_lean("theorem rec_2 (a : Nat) : 0 + a = a := by\n  omega\n")
        assert ok2 is True


def test_parse_try_this_helper():
    assert MCTSLeanProver._parse_try_this("Try this:\n  [apply] exact mul_comm a b\n") == "exact mul_comm a b"
    assert MCTSLeanProver._parse_try_this("Try this: simp only [List.append_nil]") == "simp only [List.append_nil]"
    assert MCTSLeanProver._parse_try_this("no suggestion here") is None


def test_domain_singlet_swap_atp():
    with MCTSLeanProver(mathlib_timeout_sec=60.0) as prover:
        src = (
            "import Mathlib\n"
            "import IMF.ETHUncrossingSpec\n\n"
            "theorem singlet_swap_smoke (x y u v : Bool) :\n"
            "    IMF.singlet_X1 x y u v = IMF.singlet_I1 x y u v - IMF.singlet_s x y * IMF.singlet_s u v := by\n"
            "  exact IMF.singlet_swap_uncrossing_exact x y u v\n"
        )
        ok, msg = prover.verify_lean(src)
        assert ok is True, msg


def test_pvsnp_barriers_atp():
    with MCTSLeanProver(mathlib_timeout_sec=60.0) as prover:
        src = (
            "import Mathlib\n"
            "import PvsNPDecomposition\n\n"
            "theorem pvsnp_barriers_smoke {O : Type} (P_eq : O → Prop)\n"
            "    (hA : ∃ A : O, P_eq A) (hB : ∃ B : O, ¬ P_eq B) :\n"
            "    ¬ (∀ o : O, P_eq o) ∧ ¬ (∀ o : O, ¬ P_eq o) := by\n"
            "  exact IMF.PvsNP.relativization_barrier P_eq hA hB\n\n"
            "theorem pvsnp_xor_size_smoke {n : ℕ} (c : IMF.PvsNP.BoolCircuit n) (nextW : ℕ) :\n"
            "    (IMF.PvsNP.compileCircuit c nextW).1.length ≤ 4 * c.size := by\n"
            "  exact IMF.PvsNP.compileCircuit_clauses_le c nextW\n\n"
            "theorem pvsnp_cook_levin_smoke {n : ℕ} (c : IMF.PvsNP.BoolCircuit n) :\n"
            "    (∃ x : Fin n → Bool, c.eval x = true) ↔\n"
            "      IMF.PvsNP.Satisfiable ([⟨(IMF.PvsNP.compileCircuit c n).2.1, false⟩] :: (IMF.PvsNP.compileCircuit c n).1) := by\n"
            "  exact IMF.PvsNP.circuit_sat_iff_cnf_sat c\n"
        )
        ok, msg = prover.verify_lean(src)
        assert ok is True, msg
