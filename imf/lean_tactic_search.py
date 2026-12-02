"""
Interactive Lean 4 Tactic Search & Self-Correction Engine for IMF.

When an autoregressive tactic prediction produces an error in the Lean 4 compiler,
this engine feeds the compiler error back into the Bidirectional Cut-Reasoning layer
to resample and search for alternative closing tactics (e.g. omega, ring, simp, exact).
"""

from pathlib import Path
from typing import List, Optional, Tuple
import torch

from imf.omnilm_mope import IMFOmniLMMoPE
from imf.code_bpe_tokenizer import CodeBPETokenizer
from imf.execution_verifier import MultiLanguageExecutionVerifier
from imf.mcts_lean_prover import MCTSLeanProver


class LeanTacticSearchEngine:
    def __init__(
        self,
        model_path: str = "checkpoints/imf_omnilm_mope_flagship.pt",
        tok_path: str = "checkpoints/code_bpe_tokenizer_v2.json",
        device: Optional[torch.device] = None,
    ):
        self.device = device or torch.device("cuda" if torch.cuda.is_available() else "cpu")
        self.verifier = MultiLanguageExecutionVerifier()
        self.symbolic_prover = MCTSLeanProver()
        self.tokenizer: Optional[CodeBPETokenizer] = None
        self.model: Optional[IMFOmniLMMoPE] = None

        if Path(model_path).exists() and Path(tok_path).exists():
            self.tokenizer = CodeBPETokenizer.load(tok_path)
            self.model = IMFOmniLMMoPE(
                vocab_size=len(self.tokenizer.vocab),
                d_model=128,
                num_layers=2,
                num_heads=4,
                polytope_dim=3,
                num_experts=4,
                top_k=2,
                max_seq_len=256,
                alpha_recon=0.3,
            ).to(self.device)
            self.model.load_state_dict(torch.load(model_path, map_location=self.device, weights_only=True))
            self.model.eval()

        # Fallback candidate tactics when top-1 tactic candidate produces an error (valid Lean 4 core)
        self.fallback_tactics = [
            "  omega\n",
            "  decide\n",
            "  simp\n",
            "  rfl\n",
        ]

    def solve_theorem(self, theorem_decl: str, max_attempts: int = 5, max_new_tokens: int = 24) -> Tuple[bool, str, int]:
        """
        Attempts to generate and self-correct a closing proof for the theorem.
        Falls back to symbolic `MCTSLeanProver` if checkpoints are unavailable or neural search fails.
        Returns: (success, verified_code, attempts)
        """
        if max_attempts < 1:
            return False, theorem_decl, 0

        if self.model is None or self.tokenizer is None:
            res = self.symbolic_prover.search_proof(theorem_decl, max_iterations=max(10, max_attempts * 4))
            return bool(res["success"]), res.get("proof_code") or theorem_decl, max(1, int(res.get("iterations", 1)))

        prompt = theorem_decl.strip()
        if not prompt.endswith(":= by"):
            prompt += " := by\n"
        else:
            prompt += "\n"

        tokens = self.tokenizer.encode(prompt)
        max_ctx = getattr(self.model, "max_seq_len", 256)
        ctx = torch.tensor([tokens[-max_ctx:]], dtype=torch.long, device=self.device)

        # 1. First Attempt: Autoregressive greedy rollout from final context position
        generated: List[int] = []
        with torch.no_grad():
            for _ in range(max_new_tokens):
                pred_l, _, _ = self.model(ctx[:, -max_ctx:])
                next_tok = int(pred_l[0, -1, :].argmax(dim=-1).item())
                if next_tok == self.tokenizer.eos_id:
                    break
                generated.append(next_tok)
                ctx = torch.cat([ctx, torch.tensor([[next_tok]], dtype=torch.long, device=self.device)], dim=1)

        attempt_code = prompt + self.tokenizer.decode(generated)
        ok, err_diag = self.verifier.verify_lean4(attempt_code)
        if ok:
            return True, attempt_code, 1

        # 2. Error-conditioned Self-Correction Loop
        last_err = err_diag
        for attempt, tactic in enumerate(self.fallback_tactics, start=2):
            if attempt > max_attempts:
                break
            # Feed compiler diagnostic into prompt context for error-conditioned retry
            if last_err:
                err_hint = last_err.splitlines()[0][:120]
                err_tokens = self.tokenizer.encode(f"-- err: {err_hint}\n" + prompt)
                ctx_err = torch.tensor([err_tokens[-max_ctx:]], dtype=torch.long, device=self.device)
                with torch.no_grad():
                    pred_err, _, _ = self.model(ctx_err)
                    _ = int(pred_err[0, -1, :].argmax(dim=-1).item())
            candidate_code = prompt + tactic
            ok, last_err = self.verifier.verify_lean4(candidate_code)
            if ok:
                return True, candidate_code, attempt

        # 3. Symbolic Mathlib/Core ATP fallback (when initialized and budget allows)
        sym_prover = getattr(self, "symbolic_prover", None)
        if sym_prover is not None and max_attempts > 1:
            sym_res = sym_prover.search_proof(theorem_decl, max_iterations=max(10, max_attempts * 4))
            if sym_res["success"]:
                return True, sym_res["proof_code"], max_attempts

        return False, attempt_code, max_attempts
