import torch

from imf.lean4_interactive_prover import (
    CompilerGuidedLean4Prover,
    _build_combinator_batched_closer,
    _build_combinator_batched_decision_proof,
    _extract_neural_tactic_prefixes,
    ascii_to_lean4,
    lean4_to_ascii,
    sanitize_proof_candidate,
)


class _DummyTokenizer:
    def encode(self, text: str):
        return [min(255, ord(c)) for c in text[:32]]

    def decode(self, ids):
        return "".join(chr(max(32, min(126, int(i)))) for i in ids)


def test_ascii_to_lean4_handles_out_of_range_hex_escapes():
    # Valid Mathlib Unicode roundtrips cleanly; out-of-range / surrogate hex escapes never raise ValueError
    s = "theorem t (x : ℝ) : x ≤ x"
    assert ascii_to_lean4(lean4_to_ascii(s)) == s
    assert ascii_to_lean4("__uffffff_ and __ud800_ and __u2200_") == "__uffffff_ and __ud800_ and ∀"


def test_sanitize_proof_candidate_preserves_valid_prefix_when_truncated():
    # Multi-line proof whose 4th line was truncated mid-parenthesis by max_new
    truncated = (
        "by\n"
        "  intro x hx\n"
        "  have h1 : 0 ≤ x := le_of_lt hx\n"
        "  rw [mul_comm]\n"
        "  exact mul_nonneg (sq_nonneg (x + 1"
    )
    cleaned = sanitize_proof_candidate(truncated)
    assert cleaned != "by simp"
    assert "intro x hx" in cleaned
    assert "have h1 : 0 ≤ x := le_of_lt hx" in cleaned
    assert "rw [mul_comm]" in cleaned
    assert "sq_nonneg (x + 1" not in cleaned

    # Partial `\n#` or `\n##` fragment of `### END` at chunk boundary must be stripped cleanly!
    with_hash = "by\n  rw [mul_comm]\n  ring\n\n#"
    assert sanitize_proof_candidate(with_hash) == "by\n  rw [mul_comm]\n  ring"


def test_combinator_batched_decision_and_closer_syntax():
    dec = _build_combinator_batched_decision_proof()
    assert dec.startswith("by\n  first | ")
    assert "(ring) <;> fail" in dec
    assert "(omega) <;> fail" in dec
    # Must survive sanitize_proof_candidate without corrupting multi-line parentheses!
    assert sanitize_proof_candidate(dec) == dec
    cl = _build_combinator_batched_closer()
    assert cl.startswith("first | ")
    assert "(linarith <;> fail)" in cl


def test_extract_neural_tactic_prefixes_skips_collapsed_fallback():
    raw_rollouts = [
        "by\n  rw [Complex.sq_norm]\n  simp [Complex.normSq_sub]\n  ring",
        "(((unclosed garbage",
    ]
    prefs = _extract_neural_tactic_prefixes(raw_rollouts, max_prefixes=3)
    assert "rw [Complex.sq_norm]" in prefs
    assert "rw [Complex.sq_norm]\n  simp [Complex.normSq_sub]" in prefs
    assert "simp" not in prefs


def test_three_arm_prover_strictly_separates_portfolio_and_neural(monkeypatch):
    verified_grids = []

    def _fake_verify(bench_items, grid, tag_prefix="cand", timeout_s=110.0, _parallel_root=True):
        verified_grids.append((tag_prefix, {k: list(v) for k, v in grid.items()}))
        solved = {}
        diags = {}
        for idx, prfs in grid.items():
            for p in prfs:
                if "exact rfl" in p:
                    solved[idx] = p
                    break
            if idx not in solved:
                diags[idx] = "unsolved goals\n⊢ a = a"
        return solved, diags

    def _fake_subgoals(bench_items, openers_by_idx, timeout_s=90.0, _parallel_root=True):
        return {idx: [(ops[0], "⊢ a = a")] for idx, ops in openers_by_idx.items() if ops}

    monkeypatch.setattr("imf.lean4_interactive_prover._verify_candidate_grid_lean4", _fake_verify)
    monkeypatch.setattr("imf.lean4_interactive_prover._probe_subgoals_lean4", _fake_subgoals)

    bench = [{"id": "T1", "statement": "theorem t1 (a : Nat) : a = a", "opens": []}]
    tok = _DummyTokenizer()

    # 1. Arm P (`portfolio_only=True`) makes ZERO neural calls even if model is attached
    p_prover = CompilerGuidedLean4Prover(model=None, tokenizer=tok, device=torch.device("cpu"))
    res_p = p_prover.prove_benchmark(bench, portfolio_only=True, enable_premise_rag=False)
    assert res_p["mode"] == "portfolio_only"
    assert res_p["neural_prompt_calls"] == 0
    assert res_p["neural_search_time_sec"] == 0.0
    assert res_p["lean_kernel_verify_time_sec"] >= 0.0

    # 2. Arm N (`include_portfolio=False`) injects ZERO `first | (ring; done)` or `CLOSER_TACTICS`
    verified_grids.clear()
    n_prover = CompilerGuidedLean4Prover(model=object(), tokenizer=tok, device=torch.device("cpu"))
    monkeypatch.setattr(
        n_prover,
        "_batch_generate_with_confidence",
        lambda prompts, max_new=224, temp=0.0, rep_pen=1.08, chunk_size=20: (
            ["by\n  intro h\n  simpa" for _ in prompts],
            [0.72 for _ in prompts],
        ),
    )
    res_n = n_prover.prove_benchmark(
        bench,
        n_model_rollouts=2,
        repair_rounds=1,
        include_portfolio=False,
        enable_premise_rag=False,
    )
    assert res_n["mode"] == "neural_only"
    assert res_n["neural_prompt_calls"] > 0
    all_tested_n = [cand for _, g in verified_grids for cands in g.values() for cand in cands]
    assert all("first | (ring) <;> fail" not in c for c in all_tested_n)
    assert all("all_goals first |" not in c for c in all_tested_n)


def test_line_span_mapping_exact_under_double_newline_join(monkeypatch):
    """Regression test: `\n\n.join(src_lines)` header blank lines must never shift subgoals onto the next theorem."""
    import subprocess
    from imf.lean4_interactive_prover import _probe_subgoals_lean4

    def _fake_run(cmd, input="", capture_output=True, text=True, timeout=110.0):
        # Emit an unsolved-goals error at the `done` line of EVERY `section sec_subg_...`
        out_errs = []
        cur_sec = ""
        for ln_no, ln in enumerate(input.splitlines(), start=1):
            s = ln.strip()
            if s.startswith("section sec_"):
                cur_sec = s
            elif s == "done":
                out_errs.append(f"<stdin>:{ln_no}:2: error: unsolved goals\n⊢ goal_of_{cur_sec}")
        return subprocess.CompletedProcess(cmd, 0, stdout="\n".join(out_errs), stderr="")

    monkeypatch.setattr("imf.lean4_interactive_prover.subprocess.run", _fake_run)
    bench = [
        {"id": "A", "statement": "theorem a (n : Nat)\n    (h : n = n) :\n    n = n", "opens": []},
        {"id": "B", "statement": "theorem b (m : Nat) : m = m", "opens": []},
    ]
    sg = _probe_subgoals_lean4(bench, {0: ["intros"], 1: ["intros"]}, _parallel_root=False)
    assert set(sg.keys()) == {0, 1}
    assert "sec_subg_0_0" in sg[0][0][1]
    assert "sec_subg_1_0" in sg[1][0][1]
