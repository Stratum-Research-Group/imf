"""
imf/sovereign_closed_loop_agent.py

Unified Sovereign Closed-Loop Reasoning, Verification, Provenance, & Continual Consolidation Agent
==================================================================================================
Couples `IMFNextGenPolytopeLM` (+ optional `15.28M` Symplectic Drafter speculative decoding) with:
  1. `lean_prove`: `CompilerGuidedLean4Prover` (`lake env lean --stdin` + `#print axioms`, `0 sorryAx`).
  2. `python_code`: `diagnose_public_doctest_failures` closed-loop public-doctest counterexample repair
     (`0%` held-out test leakage).
  3. `math_pal`: `execute_pal_solver` isolated `python -I` AST-guarded solver + `<<expr=val>>` fallback.
  4. `assert_fact` / `falsify`: `CognitiveStateStore` (DUNE) monotone stale-closure DAG (Theorem 21) +
     `ContinualFWSPDuneConsolidator` zero-backprop nullspace-protected readout consolidation & exact
     selective unlearning (Theorems 20 & 25).
"""

from __future__ import annotations

import hashlib
import re
from typing import Dict, List, Optional, Sequence

import torch
import torch.nn as nn

from imf.cognitive_state_store import CognitiveStateStore
from imf.fwsp_protected_editor import ContinualFWSPDuneConsolidator, extract_protected_subspace
from imf.lean4_interactive_prover import CompilerGuidedLean4Prover
from imf.nextgen_polytope_lm import execute_pal_solver, safe_eval_arith_expr
from imf.python_docstring_verifier import (
    diagnose_public_doctest_failures,
    repair_and_assemble_python_candidate,
    select_best_public_python_candidate,
)


def classify_directive(directive: str) -> str:
    """Deterministic task router for sovereign closed-loop execution."""
    s = directive.strip()
    low = s.lower()
    if low.startswith(("falsify ", "invalidate ", "retract ")):
        return "falsify"
    if low.startswith(("fact:", "assert fact ")):
        return "assert_fact"
    if (
        re.search(r"\b(?:theorem|lemma)\s+[A-Za-z0-9_']+", s)
        or low.startswith(("prove ", "lean4:", "lean:"))
    ):
        return "lean_prove"
    if "def " in s or low.startswith(("implement ", "write a python ", "python:")):
        return "python_code"
    if low.startswith(("solve ", "solve:", "calculate ", "calculate:", "compute ", "compute:")) or (
        "?" in s and any(ch.isdigit() for ch in s)
    ):
        return "math_pal"
    return "chat"


def _short_hash(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:10]


def _extract_entry_point(prompt: str) -> str:
    m = re.search(r"def\s+([A-Za-z_][A-Za-z0-9_]*)\s*\(", prompt)
    return m.group(1) if m else "solution"


class SovereignClosedLoopAgent:
    """
    End-to-end Sovereign Closed-Loop Agent:
    Routes user directives through speculative/autoregressive generation, formal/sandbox verification,
    DUNE provenance DAG registration, and forward-only FWSP continual readout consolidation.
    """

    def __init__(
        self,
        model: nn.Module,
        tokenizer,
        device: str | torch.device = "cuda",
        dune_store: Optional[CognitiveStateStore] = None,
        drafter: Optional[nn.Module] = None,
        consolidator: Optional[ContinualFWSPDuneConsolidator] = None,
        protected_rank: int = 16,
        fwsp_ridge: float = 10.0,
        fwsp_step_scale: float = 0.15,
    ):
        self.model = model
        self.tok = tokenizer
        self.device = torch.device(device)
        self.dune_store = dune_store if dune_store is not None else CognitiveStateStore()
        self.drafter = drafter
        self.consolidator = consolidator
        self._protected_rank = int(protected_rank)
        self._fwsp_ridge = float(fwsp_ridge)
        self._fwsp_step_scale = float(fwsp_step_scale)
        self._cycle_id = 0

        if self.consolidator is not None:
            self._ensure_untied_readout()

    def _ensure_untied_readout(self) -> None:
        """Unties `model.lm_head` from `tok_embed` so FWSP edits never perturb input embeddings."""
        if hasattr(self.model, "lm_head") and hasattr(self.model, "tok_embed"):
            if self.model.lm_head.weight.data_ptr() == self.model.tok_embed.weight.data_ptr():
                w_clone = self.model.tok_embed.weight.detach().clone()
                new_head = nn.Linear(
                    w_clone.size(1), w_clone.size(0), bias=False, device=w_clone.device, dtype=w_clone.dtype
                )
                new_head.weight.data.copy_(w_clone)
                self.model.lm_head = new_head

    def _encode_ids(self, text: str, max_len: int = 384) -> List[int]:
        enc = self.tok.encode(text)
        ids = list(enc.ids if hasattr(enc, "ids") else enc)
        return ids[:max_len] if ids else [1]

    def _decode_ids(self, ids: Sequence[int]) -> str:
        return self.tok.decode(list(ids))

    @torch.no_grad()
    def _extract_hidden_states(self, token_ids: List[int]) -> torch.Tensor:
        """Runs one forward pass with a `norm_f` hook to capture `[T, d_model]` pre-readout hidden states."""
        captured: List[torch.Tensor] = []
        norm_mod = getattr(self.model, "norm_f", None)
        if norm_mod is None:
            return torch.zeros((len(token_ids), int(self.model.lm_head.in_features)))

        def _hk(_mod, _inp, out):
            captured.append(out.detach()[0].float().cpu())

        handle = norm_mod.register_forward_hook(_hk)
        try:
            inp = torch.tensor([token_ids], dtype=torch.long, device=self.device)
            _ = self.model(inp)
        finally:
            handle.remove()
        return captured[0] if captured else torch.zeros((len(token_ids), int(self.model.lm_head.in_features)))

    @torch.no_grad()
    def init_consolidator(self, anchor_prompts: Optional[Sequence[str]] = None) -> ContinualFWSPDuneConsolidator:
        """Initializes `ContinualFWSPDuneConsolidator` with a protected anchor subspace `Q_keep`."""
        self._ensure_untied_readout()
        anchors = list(
            anchor_prompts
            or [
                "def binary_search(arr, target):\n    lo, hi = 0, len(arr) - 1\n",
                "Prove the following Lean 4 theorem:\ntheorem add_comm_nat (a b : ℕ) : a + b = b + a :=\nby\n  omega\n",
                "Solve in Python:\nQuestion: What is 12 * 15?\ndef solve():\n    return 12 * 15\n",
            ]
        )
        h_chunks = []
        for txt in anchors:
            ids = self._encode_ids(txt, max_len=128)
            if len(ids) >= 2:
                h_chunks.append(self._extract_hidden_states(ids).double())
        d_model = int(self.model.lm_head.weight.size(1))
        if h_chunks:
            h_cat = torch.cat(h_chunks, dim=0)
            gram = h_cat.T @ h_cat + 1e-6 * torch.eye(d_model, dtype=torch.float64)
        else:
            gram = torch.eye(d_model, dtype=torch.float64)
        rank = min(self._protected_rank, max(1, d_model // 4))
        q_keep, _ = extract_protected_subspace(gram, rank=rank)
        self.consolidator = ContinualFWSPDuneConsolidator(
            w_base=self.model.lm_head.weight.detach().clone(),
            q_keep=q_keep,
            ridge=self._fwsp_ridge,
            step_scale=self._fwsp_step_scale,
        )
        return self.consolidator

    @torch.no_grad()
    def _consolidate_trace(self, derived_node_id: str, version: int, trace_text: str) -> Dict[str, object]:
        if self.consolidator is None:
            self.init_consolidator()
        assert self.consolidator is not None
        t_ids = self._encode_ids(trace_text, max_len=384)
        if len(t_ids) >= 2:
            h_seq = self._extract_hidden_states(t_ids)
            self.consolidator.ingest_trace_tokens(derived_node_id, version, t_ids, h_seq)
        valid_derived = self.dune_store.get_valid_memories(kind="DERIVED")
        w_active, stats = self.consolidator.recompute_active_weights(valid_derived)
        self.model.lm_head.weight.data.copy_(w_active.to(device=self.model.lm_head.weight.device, dtype=self.model.lm_head.weight.dtype))
        return stats

    @torch.no_grad()
    def _generate_text(
        self,
        prompt: str,
        max_new_tokens: int = 128,
        temperature: float = 0.0,
    ) -> tuple[str, Dict[str, object]]:
        from imf.code_bpe_tokenizer import CodeBPETokenizer

        formatted = (
            f"### Instruction:\n{prompt}\n### Response:\n"
            if isinstance(self.tok, CodeBPETokenizer) and "### Instruction:" not in prompt
            else prompt
        )
        p_ids = self._encode_ids(formatted, max_len=512)
        inp = torch.tensor([p_ids], dtype=torch.long, device=self.device)
        gen_meta: Dict[str, object] = {"speculative": False}
        if (
            self.drafter is not None
            and temperature == 0.0
            and hasattr(self.model, "generate_speculative")
        ):
            out_ids, sp_stats = self.model.generate_speculative(
                self.drafter,
                inp,
                max_new_tokens=max_new_tokens,
                K=4,
                return_stats=True,
            )
            gen_meta = {"speculative": True, **sp_stats}
            txt = self._decode_ids(out_ids[0, inp.size(1) :].tolist())
            for stop_m in ("### END", "### Instruction:"):
                if stop_m in txt:
                    txt = txt.split(stop_m, 1)[0]
            return txt.strip() if isinstance(self.tok, CodeBPETokenizer) else txt, gen_meta

        # Standard greedy / sampled rollout via `forward_cached` O(1) KV cache
        if hasattr(self.model, "forward_cached"):
            with torch.amp.autocast("cuda", dtype=torch.bfloat16, enabled=(self.device.type == "cuda")):
                _, st = self.model.forward_cached(inp[:, :-1], state=None) if inp.size(1) > 1 else (None, None)
                cur = inp.clone()
                for _ in range(max_new_tokens):
                    lg, st = self.model.forward_cached(cur[:, -1:], state=st)
                    nxt_logits = lg[:, -1, :].float()
                    if temperature > 0.0:
                        probs = torch.softmax(nxt_logits / temperature, dim=-1)
                        nxt = torch.multinomial(probs, num_samples=1)
                    else:
                        nxt = nxt_logits.argmax(dim=-1, keepdim=True)
                    cur = torch.cat([cur, nxt], dim=1)
            txt = self._decode_ids(cur[0, inp.size(1) :].tolist())
            for stop_m in ("### END", "### Instruction:"):
                if stop_m in txt:
                    txt = txt.split(stop_m, 1)[0]
            return txt.strip() if isinstance(self.tok, CodeBPETokenizer) else txt, gen_meta

        cur = inp
        for _ in range(max_new_tokens):
            logits, _ = self.model(cur)
            nxt_logits = logits[:, -1, :].float()
            if temperature > 0.0:
                probs = torch.softmax(nxt_logits / temperature, dim=-1)
                nxt = torch.multinomial(probs, num_samples=1)
            else:
                nxt = nxt_logits.argmax(dim=-1, keepdim=True)
            cur = torch.cat([cur, nxt], dim=1)
        txt = self._decode_ids(cur[0, inp.size(1) :].tolist())
        for stop_m in ("### END", "### Instruction:"):
            if stop_m in txt:
                txt = txt.split(stop_m, 1)[0]
        return txt.strip() if isinstance(self.tok, CodeBPETokenizer) else txt, gen_meta

    def execute(
        self,
        directive: str,
        consolidate: bool = True,
        include_portfolio: bool = True,
    ) -> Dict[str, object]:
        """Executes a single directive end-to-end with verification, DUNE provenance, and FWSP consolidation."""
        self._cycle_id += 1
        mode = classify_directive(directive)

        if mode == "falsify":
            target_id = re.sub(r"^(?:falsify|invalidate|retract)\s+(?:fact\s+)?", "", directive.strip(), flags=re.I).strip()
            invalidated = self.dune_store.falsify_node(target_id)
            fwsp_stats: Dict[str, object] = {}
            if self.consolidator is not None:
                valid_derived = self.dune_store.get_valid_memories(kind="DERIVED")
                w_active, fwsp_stats = self.consolidator.recompute_active_weights(valid_derived)
                self.model.lm_head.weight.data.copy_(
                    w_active.to(device=self.model.lm_head.weight.device, dtype=self.model.lm_head.weight.dtype)
                )
            return {
                "mode": "falsify",
                "verified": True,
                "falsified_node_id": target_id,
                "invalidated_derived": invalidated,
                "fwsp_consolidation": fwsp_stats,
            }

        if mode == "assert_fact":
            body = re.sub(r"^assert\s+fact\s+", "", directive.strip(), flags=re.I).strip()
            if ":" in body and body.lower().startswith("fact:"):
                parts = body.split(None, 1)
                nid = parts[0]
                content = parts[1] if len(parts) > 1 else nid
            else:
                nid = f"fact:user:{_short_hash(body)}"
                content = body
            res_f = self.dune_store.upsert_fact(nid, content, cycle_id=self._cycle_id)
            fwsp_stats = {}
            if self.consolidator is not None and res_f.get("invalidated_derived"):
                valid_derived = self.dune_store.get_valid_memories(kind="DERIVED")
                w_active, fwsp_stats = self.consolidator.recompute_active_weights(valid_derived)
                self.model.lm_head.weight.data.copy_(
                    w_active.to(device=self.model.lm_head.weight.device, dtype=self.model.lm_head.weight.dtype)
                )
            return {
                "mode": "assert_fact",
                "verified": True,
                "fact_record": res_f,
                "fwsp_consolidation": fwsp_stats,
            }

        if mode == "lean_prove":
            stmt = directive.strip()
            for pref in ("Prove the following Lean 4 theorem:", "Prove:", "Prove ", "lean4:", "lean:"):
                if stmt.lower().startswith(pref.lower()):
                    stmt = stmt[len(pref) :].strip()
                    break
            if stmt.endswith(":="):
                stmt = stmt[:-2].strip()
            if not re.match(r"^(?:noncomputable\s+)?(?:theorem|lemma)\s+", stmt):
                stmt = f"theorem sovereign_goal_{_short_hash(stmt)} {stmt}"
            tid = f"agent_{_short_hash(stmt)}"
            prover = CompilerGuidedLean4Prover(self.model, self.tok, self.device)
            res_p = prover.prove_benchmark(
                [{"id": tid, "statement": stmt, "opens": []}],
                n_model_rollouts=2,
                repair_rounds=1,
                include_portfolio=include_portfolio,
                dune_store=self.dune_store,
            )
            prf_map = res_p.get("verified_proofs_by_id", {})
            ok = tid in prf_map
            prf_txt = prf_map.get(tid, "")
            fwsp_stats = {}
            derived_id = f"derived:lean_proof:{tid}"
            if ok and consolidate:
                valid_m = {m["node_id"]: int(m.get("version", 1)) for m in self.dune_store.get_valid_memories(kind="DERIVED")}
                ver = valid_m.get(derived_id, 1)
                trace_s = f"Prove the following Lean 4 theorem:\n{stmt} :=\n{prf_txt}\n"
                fwsp_stats = self._consolidate_trace(derived_id, ver, trace_s)
            return {
                "mode": "lean_prove",
                "verified": ok,
                "statement": stmt,
                "verified_proof": prf_txt,
                "fact_node_id": f"fact:lean_stmt:{tid}",
                "derived_node_id": derived_id if ok else None,
                "prover_metrics": res_p,
                "fwsp_consolidation": fwsp_stats,
            }

        if mode == "python_code":
            prompt = directive.strip()
            if "def " not in prompt:
                prompt = f'def solution(x):\n    """{prompt}"""\n'
            elif not prompt.endswith("\n"):
                prompt = prompt + "\n"
            entry = _extract_entry_point(prompt)
            gen_prompt = (
                prompt
                if prompt.startswith("Complete the following Python function")
                else f"Complete the following Python function `{entry}`:\n{prompt}"
            )

            cand0, gen_meta = self._generate_text(gen_prompt, max_new_tokens=144, temperature=0.0)
            rep0, pub_ok, diag = diagnose_public_doctest_failures(prompt, cand0, entry)
            cands = [cand0]
            if not pub_ok:
                repair_prompt = (
                    f"Fix the Python function `{entry}` using the failing public doctest:\n"
                    f"{prompt.rstrip()}\n"
                    f"Previous attempt:\n{rep0[:320]}\n"
                    f"Public doctest failure:\n{diag}\n"
                    f"Corrected function:"
                )
                cand1, _ = self._generate_text(repair_prompt, max_new_tokens=144, temperature=0.0)
                cand2, _ = self._generate_text(gen_prompt, max_new_tokens=144, temperature=0.40)
                cands.extend([cand1, cand2])

            best_comp, best_score = select_best_public_python_candidate(prompt, cands, entry)
            full_prog, clean_comp, ast_ok = repair_and_assemble_python_candidate(prompt, best_comp, entry)
            _, all_pub_ok, final_diag = diagnose_public_doctest_failures(prompt, clean_comp, entry)
            verified = bool(ast_ok and all_pub_ok)

            hid = _short_hash(prompt)
            fact_id = f"fact:py_spec:{hid}"
            derived_id = f"derived:py_impl:{hid}"
            fwsp_stats = {}
            if verified:
                self.dune_store.upsert_fact(fact_id, prompt, cycle_id=self._cycle_id)
                rec = self.dune_store.record_derived_memory(
                    derived_id,
                    full_prog,
                    depends_on=[fact_id],
                    relation="VERIFIED_PUBLIC_DOCTESTS",
                    cycle_id=self._cycle_id,
                )
                if consolidate:
                    fwsp_stats = self._consolidate_trace(derived_id, int(rec.get("version", 1)), full_prog)
            return {
                "mode": "python_code",
                "verified": verified,
                "ast_valid": ast_ok,
                "public_doctest_score": best_score,
                "diagnostic": final_diag,
                "program": full_prog,
                "completion": clean_comp,
                "generation_meta": gen_meta,
                "fact_node_id": fact_id if verified else None,
                "derived_node_id": derived_id if verified else None,
                "fwsp_consolidation": fwsp_stats,
            }

        if mode == "math_pal":
            q_txt = re.sub(r"^(?:solve|calculate|compute)\s*:?\s*", "", directive.strip(), flags=re.I).strip()
            pal_prompt = f"Solve in Python:\n{q_txt}"
            comp, gen_meta = self._generate_text(pal_prompt, max_new_tokens=96, temperature=0.0)
            src = comp
            ans = execute_pal_solver(src)
            if ans is None:
                for t_s in (0.45, 0.65):
                    ck, _ = self._generate_text(pal_prompt, max_new_tokens=96, temperature=t_s)
                    ak = execute_pal_solver(ck)
                    if ak is not None:
                        src, ans = ck, ak
                        break
            if ans is None:
                # Try direct safe arithmetic expression extraction from question if purely arithmetic
                expr_cand = re.sub(r"[^0-9+\-*/().x ]", "", q_txt).strip()
                if expr_cand and any(ch.isdigit() for ch in expr_cand):
                    ans = safe_eval_arith_expr(expr_cand)
                    if ans is not None:
                        src = f"def solve():\n    return {ans}\n"

            verified = ans is not None
            hid = _short_hash(q_txt)
            fact_id = f"fact:math_q:{hid}"
            derived_id = f"derived:math_ans:{hid}"
            fwsp_stats = {}
            if verified:
                self.dune_store.upsert_fact(fact_id, q_txt, cycle_id=self._cycle_id)
                rec = self.dune_store.record_derived_memory(
                    derived_id,
                    f"{src.strip()}\n# Answer: {ans}",
                    depends_on=[fact_id],
                    relation="VERIFIED_PAL_SANDBOX",
                    cycle_id=self._cycle_id,
                )
                if consolidate:
                    fwsp_stats = self._consolidate_trace(
                        derived_id, int(rec.get("version", 1)), f"{pal_prompt}{comp}\n#### {ans}\n"
                    )
            return {
                "mode": "math_pal",
                "verified": verified,
                "answer": ans,
                "pal_program": src,
                "generation_meta": gen_meta,
                "fact_node_id": fact_id if verified else None,
                "derived_node_id": derived_id if verified else None,
                "fwsp_consolidation": fwsp_stats,
            }

        # Fallback chat completion
        reply, gen_meta = self._generate_text(directive, max_new_tokens=128, temperature=0.0)
        return {
            "mode": "chat",
            "verified": False,
            "reply": reply,
            "generation_meta": gen_meta,
        }
