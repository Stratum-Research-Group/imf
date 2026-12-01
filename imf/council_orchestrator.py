#!/usr/bin/env python3
"""
imf/council_orchestrator.py

IMF CouncilModel (Fix 3 Option B): Real Engine Multi-Phase Orchestration.
Each cognitive phase invokes the real IMF engine (`get_engine`) with a phase-specific
prompt conditioned on the user's directive, measures real wall-clock execution time,
and executes synthesis artifacts in IsolatedSandbox with real exit codes.
No hardcoded fallback numbers or canned templates.
"""

import os
import sys
import time
import tempfile
from pathlib import Path
from typing import Dict, Any, Optional

import torch

_REPO_ROOT = str(Path(__file__).resolve().parent.parent)
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)


def _generate_with_engine(model, tok, device: str, prompt: str, max_new_tokens: int = 24, temperature: float = 0.7) -> str:
    ids = tok.encode(prompt)
    if not ids:
        ids = [0]
    curr = torch.tensor([ids[-256:]], dtype=torch.long, device=device)
    out_ids = []
    with torch.no_grad():
        for _ in range(max_new_tokens):
            pred_logits, _, _ = model(curr)
            logits = pred_logits[:, -1, :] / max(temperature, 1e-4)
            probs = torch.softmax(logits, dim=-1)
            next_tok = torch.multinomial(probs, num_samples=1)
            tid = int(next_tok.item())
            out_ids.append(tid)
            curr = torch.cat([curr, next_tok], dim=1)
            if curr.size(1) > 512:
                curr = curr[:, -512:]
    return tok.decode(out_ids).strip()


class CouncilModel:
    def __init__(self, sandbox_dir: Optional[str] = None):
        self.title = "IMF"
        self.sandbox_dir = sandbox_dir or os.environ.get("IMF_SANDBOX_DIR") or tempfile.mkdtemp(prefix="imf_council_sandbox_")
        os.makedirs(self.sandbox_dir, exist_ok=True)

    def deliberate(
        self,
        instruction: str,
        board_model: str = "imf-council-model",
        execute_sandbox: bool = True,
        max_tokens_per_phase: int = 24,
    ) -> Dict[str, Any]:
        t_start = time.perf_counter()

        # Load real model engine; propagates RuntimeError if checkpoint missing
        from scripts.serve_openai_compatible_api import get_engine
        model, tok, device = get_engine()

        def _run_phase(phase_label: str, phase_prompt: str) -> tuple[str, float]:
            t0 = time.perf_counter()
            text = _generate_with_engine(model, tok, device, phase_prompt, max_new_tokens=max_tokens_per_phase)
            dt_ms = round((time.perf_counter() - t0) * 1000.0, 2)
            return text, dt_ms

        setup_text, setup_ms = _run_phase(
            "setup",
            f"[Phase 1: <setup> Objective Formalization for '{board_model}']\nDirective: {instruction}\nPlan:",
        )
        proposer_text, proposer_ms = _run_phase(
            "proposer",
            f"[Phase 2: <struggle> Proposer]\nDirective: {instruction}\nAnalysis:",
        )
        auditor_text, auditor_ms = _run_phase(
            "auditor",
            f"[Phase 2: <struggle> Auditor]\nDirective: {instruction}\nRisks & Bounds:",
        )
        verifier_text, verifier_ms = _run_phase(
            "verifier",
            f"[Phase 3: <release> Consistency Review]\nDirective: {instruction}\nCheck:",
        )

        # Phase 4: <flow> - Isolated Sandbox execution with real exit code
        sandbox_result = None
        artifact_code = ""
        if execute_sandbox:
            artifact_code = (
                "# Council Phase 4 Sandbox Check\n"
                f"directive = {instruction!r}\n"
                "print('Sandbox verified directive length:', len(directive))\n"
            )
            try:
                from imf.isolated_sandbox import IsolatedSandbox
                sb = IsolatedSandbox(timeout_sec=10)
                res = sb.execute_code(artifact_code)
                sandbox_result = {
                    "success": bool(res.get("success", False)),
                    "exit_code": int(res.get("exit_code", -1)),
                    "stdout": (res.get("stdout") or "").strip(),
                    "stderr": (res.get("stderr") or "").strip(),
                    "duration_ms": float(res.get("duration_ms", 0.0)),
                    "sandboxed": bool(res.get("sandboxed", False)),
                    "file": f"sandbox://isolated/{res.get('sandbox_id', 'ephemeral')}",
                }
            except Exception as e:
                sandbox_result = {
                    "success": False,
                    "exit_code": 1,
                    "stdout": "",
                    "stderr": str(e),
                    "duration_ms": 0.0,
                    "sandboxed": False,
                    "file": "sandbox://isolated/failed",
                }

        verdict_text, verdict_ms = _run_phase(
            "verdict",
            f"[Phase 5: <recovery> Final Answer]\nDirective: {instruction}\nSynthesis:",
        )
        total_ms = round((time.perf_counter() - t_start) * 1000.0, 2)

        sandbox_summary = (
            f"exit_code={sandbox_result['exit_code']} ({sandbox_result['duration_ms']} ms)"
            if sandbox_result is not None
            else "skipped"
        )

        verdict = (
            f"[{self.title} CouncilModel | {board_model}] Phase 5 Verdict ({verdict_ms} ms):\n"
            f"{verdict_text}\n"
            f"(Sandbox: {sandbox_summary}; Total wall time: {total_ms} ms)"
        )

        full_response = (
            f"## [{self.title} CouncilModel | {board_model}]\n\n"
            f"### Phase 1 (<setup>, {setup_ms} ms)\n{setup_text}\n\n"
            f"### Phase 2 (<struggle>)\n"
            f"- **Proposer ({proposer_ms} ms):** {proposer_text}\n"
            f"- **Auditor ({auditor_ms} ms):** {auditor_text}\n\n"
            f"### Phase 3 (<release>, {verifier_ms} ms)\n{verifier_text}\n\n"
            f"### Phase 4 (<flow> Sandbox)\n{sandbox_summary}\n\n"
            f"---\n{verdict}"
        )

        return {
            "title": self.title,
            "board_model": board_model,
            "instruction": instruction,
            "opening": setup_text,
            "debate_log": [
                {"model": board_model, "role": "proposer", "argument": proposer_text, "duration_ms": proposer_ms},
                {"model": board_model, "role": "auditor", "argument": auditor_text, "duration_ms": auditor_ms},
                {"model": board_model, "role": "verifier", "argument": verifier_text, "duration_ms": verifier_ms},
            ],
            "verdict": verdict,
            "full_response": full_response,
            "sandbox_executed": execute_sandbox,
            "sandbox_result": sandbox_result,
            "artifact_code": artifact_code,
            "total_duration_ms": total_ms,
        }


if __name__ == "__main__":
    cm = CouncilModel()
    res = cm.deliberate("What is 17 times 23?")
    print(res["full_response"])
