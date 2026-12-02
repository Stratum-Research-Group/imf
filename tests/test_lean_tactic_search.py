"""Tests for LeanTacticSearchEngine checkpoint-free fallback and Stage 7 CLI wiring."""

import subprocess
import sys
from pathlib import Path

from imf.lean_tactic_search import LeanTacticSearchEngine


def test_tactic_search_engine_symbolic_fallback():
    engine = LeanTacticSearchEngine(
        model_path="checkpoints/nonexistent_model.pt",
        tok_path="checkpoints/nonexistent_tok.json",
    )
    try:
        assert engine.model is None
        ok, code, attempts = engine.solve_theorem("theorem fallback_add (a b : Nat) : a + b = b + a")
        assert ok is True
        assert attempts >= 1
        assert "omega" in code
    finally:
        engine.symbolic_prover.close()


def test_run_megagym_pipeline_accepts_auto_prove_flag():
    repo_root = Path(__file__).resolve().parent.parent
    res = subprocess.run(
        [sys.executable, str(repo_root / "scripts" / "run_megagym_pipeline.py"), "--help"],
        capture_output=True,
        text=True,
        cwd=str(repo_root),
        timeout=30,
    )
    assert res.returncode == 0
    assert "--auto-prove" in res.stdout
