"""
Unit tests for Stage 2 programmatic zero-leakage quarantine, clean function/body
extraction, and isolated `python -I -c` execution verification.
"""

from __future__ import annotations

from pathlib import Path

import pytest

_HUMANEVAL_PATH = Path("data/expanded_corpus/HumanEval.json")

from scripts.run_stage2_clean_code_rlvr_and_1b_pipeline import (
    _batch_exec_python_harnesses,
    _exec_python_snippet_with_tests,
    _extract_clean_fn_and_body,
    _is_pair_quarantine_clean,
    assert_python_pairs_quarantined,
    load_holdout_quarantine_sets,
)


@pytest.mark.skipif(not _HUMANEVAL_PATH.exists(), reason="data/expanded_corpus/HumanEval.json not present in CI")
def test_quarantine_rejects_humaneval_and_mbpp25_leakage():
    qsets = load_holdout_quarantine_sets()
    assert len(qsets["he_prompts"]) == 164
    assert len(qsets["he_names"]) == 158
    assert len(qsets["mbpp_hold_names"]) >= 20

    clean_pairs = [
        (
            "Complete the following Python function `stage2_safe_sum_squares`:\ndef stage2_safe_sum_squares(xs):\n    \"\"\"Sum squares.\"\"\"",
            "def stage2_safe_sum_squares(xs):\n    return sum(x * x for x in xs)",
        )
    ]
    res = assert_python_pairs_quarantined(clean_pairs, qsets)
    assert res["humaneval_164_fn_overlap"] == 0
    assert res["mbpp_25_holdout_overlap"] == 0

    leaked_he_fn = next(iter(qsets["he_names"]))
    with pytest.raises(AssertionError):
        assert_python_pairs_quarantined(
            [("Implement helper:", f"def {leaked_he_fn}(x):\n    return x")],
            qsets,
        )

    leaked_mbpp_fn = next(iter(qsets["mbpp_hold_names"]))
    with pytest.raises(AssertionError):
        assert_python_pairs_quarantined(
            [("Implement helper:", f"def {leaked_mbpp_fn}(x):\n    return x")],
            qsets,
        )


def test_extract_clean_fn_strips_inner_docstring_and_verifies_execution():
    src = '''import math

def hyp_norm(a: float, b: float) -> float:
    """Computes Euclidean norm.
    >>> hyp_norm(3.0, 4.0)
    5.0
    """
    return math.hypot(a, b)
'''
    parsed = _extract_clean_fn_and_body(src)
    assert parsed is not None
    fn_name, prefix_imports, sig_line, clean_full_def, indented_body = parsed
    assert fn_name == "hyp_norm"
    assert prefix_imports == "import math"
    assert '"""' not in clean_full_def
    assert indented_body == "    return math.hypot(a, b)"

    prog = f"{prefix_imports}\n\n{clean_full_def}"
    assert _exec_python_snippet_with_tests(prog, ["assert hyp_norm(3.0, 4.0) == 5.0"])
    assert not _exec_python_snippet_with_tests(prog, ["assert hyp_norm(3.0, 4.0) == 6.0"])


@pytest.mark.skipif(not _HUMANEVAL_PATH.exists(), reason="data/expanded_corpus/HumanEval.json not present in CI")
def test_helper_function_leakage_filter_and_batch_harness():
    qsets = load_holdout_quarantine_sets()
    leaked_helper = next(iter(qsets["he_names"]))
    multi_fn_code = f"def {leaked_helper}(n):\n    return n + 1\n\ndef safe_outer_wrapper(n):\n    return {leaked_helper}(n)\n"
    assert not _is_pair_quarantine_clean("Implement `safe_outer_wrapper`:", multi_fn_code, qsets)

    flags = _batch_exec_python_harnesses(
        [
            "def f_ok(x):\n    return x * 2\nassert f_ok(3) == 6\n",
            "def f_bad(x):\n    return x + 1\nassert f_bad(3) == 99\n",
        ],
        chunk_size=8,
    )
    assert flags == [True, False]


@pytest.mark.skipif(not __import__("torch").cuda.is_available(), reason="CUDA required for BF16 mixed-dtype check")
def test_router_gate_supports_mixed_muon_bf16_fp32_dtypes():
    import torch
    from imf.clutch_inspector import audit_router_and_init_gate
    from imf.nextgen_polytope_lm import IMFNextGenPolytopeLM
    from scripts.run_wave2_1b_and_pal import prepare_1b_muon_dtypes

    dev = torch.device("cuda")
    m = IMFNextGenPolytopeLM(vocab_size=256, d_model=128, num_layers=2, num_heads=4, num_experts=8, top_k=2).to(dev)
    prepare_1b_muon_dtypes(m)
    rg = audit_router_and_init_gate(m, probe_n=256, seq_len=32, raise_on_fail=False, device=dev)
    assert "passed" in rg and len(rg["layers"]) == 2
