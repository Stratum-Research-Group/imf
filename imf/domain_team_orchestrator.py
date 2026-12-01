"""
imf/domain_team_orchestrator.py

IMF Domain Squad Orchestrator (Fix 4 Option B):
- Loads dedicated IMF weights per squad from a checkpoint map configured via
  `IMF_SQUAD_CHECKPOINT_MAP` (JSON file path or JSON dict string) or
  `checkpoints/squad_checkpoints.json`.
- Raises `SquadWeightsNotFoundError` when a requested squad has no mapped IMF
  checkpoint on disk so the server returns HTTP 404 ("no IMF weights for <name>").
- Zero stock-model (Ollama / HuggingFace) fallbacks and zero template strings.
"""

import json
import os
from typing import Dict, Any, List, Optional

import torch

_SQUAD_ENGINE_CACHE: Dict[str, Any] = {}


class SquadWeightsNotFoundError(FileNotFoundError):
    """Raised when no IMF weights checkpoint is mapped or found for a squad model id."""


def load_squad_checkpoint_map() -> Dict[str, str]:
    """Loads squad-id -> checkpoint-path mapping from env or checkpoints/squad_checkpoints.json."""
    env_val = os.environ.get("IMF_SQUAD_CHECKPOINT_MAP", "").strip()
    if env_val:
        if env_val.startswith("{"):
            return json.loads(env_val)
        if os.path.exists(env_val):
            with open(env_val, "r", encoding="utf-8") as f:
                return json.load(f)
        raise SquadWeightsNotFoundError(f"IMF_SQUAD_CHECKPOINT_MAP file not found: {env_val}")

    default_map_path = "checkpoints/squad_checkpoints.json"
    if os.path.exists(default_map_path):
        with open(default_map_path, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}


SQUAD_REGISTRY = {
    "imf-coders": {"domain": "Systems Software, Compilers & Refactoring"},
    "imf-planners": {"domain": "Autonomous Roadmapping & Task Decomposition"},
    "imf-itsec": {"domain": "Security, Vulnerability Analysis & Hardening"},
    "imf-reverse": {"domain": "Binary Decompilation, Firmware & Protocol Recovery"},
    "imf-chemistry": {"domain": "Molecular Property Modeling & Reaction Synthesis"},
    "imf-math": {"domain": "Formal Verification & Algebraic Geometry"},
    "imf-bio": {"domain": "Structural Biology & Proteomics"},
    "imf-genomics": {"domain": "Genomic Alignment & Epigenomics"},
    "imf-medical": {"domain": "Biomedical Research & Clinical Informatics"},
    "imf-physics": {"domain": "Symplectic Mechanics & Differential Geometry"},
    "imf-systems": {"domain": "Kernel I/O, DMA & Linux Storage"},
    "imf-robotics": {"domain": "Control Loops & Trajectory Planning"},
    "imf-multimodal": {"domain": "Cross-Modal Manifold Representation"},
}


def parse_team_and_generation(model_name: str) -> tuple[str, str, Dict[str, Any]]:
    norm = model_name.lower().strip().replace("imf-team-", "imf-")
    gen = "A"
    if norm.endswith("-a"):
        gen, base = "A", norm[:-2]
    elif norm.endswith("-b"):
        gen, base = "B", norm[:-2]
    elif norm.endswith("-c"):
        gen, base = "C", norm[:-2]
    else:
        base = norm

    matched_key = None
    for k in SQUAD_REGISTRY:
        if base == k or base == k.replace("imf-", ""):
            matched_key = k
            break
    if not matched_key:
        for k in SQUAD_REGISTRY:
            if k.replace("imf-", "") in base:
                matched_key = k
                break
    if not matched_key:
        matched_key = base
    return matched_key, gen, SQUAD_REGISTRY.get(matched_key, {"domain": matched_key})


def _get_squad_engine(ckpt_path: str):
    if ckpt_path in _SQUAD_ENGINE_CACHE:
        return _SQUAD_ENGINE_CACHE[ckpt_path]

    from imf.code_bpe_tokenizer import CodeBPETokenizer
    from imf.joint_recon_predictor import IMFJointReconPredictorLM
    from imf.imf_model_loader import load_imf_state_dict

    tok_path = "checkpoints/hybrid_bpe_tokenizer_4k.json"
    if not os.path.exists(tok_path):
        raise RuntimeError(f"IMF tokenizer not found: {tok_path}")

    device = "cuda" if torch.cuda.is_available() else "cpu"
    tok = CodeBPETokenizer.load(tok_path)
    model = IMFJointReconPredictorLM(
        vocab_size=len(tok.vocab),
        d_model=576,
        num_layers=16,
        num_heads=8,
        polytope_dim=8,
        num_experts=16,
        top_k=2,
        max_seq_len=4096,
        alpha_recon=0.2,
    ).to(device)

    sd = load_imf_state_dict(ckpt_path, device="cpu")
    if "pos_embed" in sd and sd["pos_embed"].shape != model.pos_embed.shape:
        import torch.nn.functional as F
        ckpt_pos = sd["pos_embed"].permute(0, 2, 1)
        sd["pos_embed"] = F.interpolate(
            ckpt_pos, size=model.pos_embed.shape[1], mode="linear", align_corners=False
        ).permute(0, 2, 1)

    res = model.load_state_dict(sd, strict=False)
    bad_missing = [k for k in res.missing_keys if not k.endswith(".scale")]
    if res.unexpected_keys or bad_missing:
        raise RuntimeError(
            f"Squad checkpoint key mismatch for {ckpt_path}: missing={bad_missing}, unexpected={res.unexpected_keys}"
        )
    model.eval()
    _SQUAD_ENGINE_CACHE[ckpt_path] = (model, tok, device)
    return model, tok, device


def dispatch_domain_squad(
    model_name: str,
    user_instruction: str,
    history: Optional[List[Dict[str, str]]] = None,
    max_tokens: Optional[int] = 128,
    temperature: Optional[float] = 0.7,
) -> Dict[str, Any]:
    """
    Executes an IMF-weight domain squad query strictly using mapped IMF checkpoints.
    Raises SquadWeightsNotFoundError if no checkpoint is configured or present on disk.
    """
    norm_name = model_name.lower().strip()
    ckpt_map = load_squad_checkpoint_map()
    team_key, gen, team_meta = parse_team_and_generation(norm_name)

    ckpt_path = ckpt_map.get(norm_name) or ckpt_map.get(f"{team_key}-{gen.lower()}") or ckpt_map.get(team_key)
    if not ckpt_path or not os.path.exists(ckpt_path):
        raise SquadWeightsNotFoundError(f"no IMF weights for {model_name}")

    model, tok, device = _get_squad_engine(ckpt_path)

    prompt = f"[{team_key.upper()} | {team_meta['domain']}]\nUser: {user_instruction}\nResponse:"
    ids = tok.encode(prompt) or [0]
    curr = torch.tensor([ids[-512:]], dtype=torch.long, device=device)
    max_gen = min(max_tokens or 128, int(os.environ.get("IMF_MAX_NEW_TOKENS", "128")))

    out_ids = []
    with torch.no_grad():
        for _ in range(max_gen):
            pred_logits, _, _ = model(curr)
            logits = pred_logits[:, -1, :] / max(temperature or 0.7, 1e-4)
            probs = torch.softmax(logits, dim=-1)
            next_tok = torch.multinomial(probs, num_samples=1)
            out_ids.append(int(next_tok.item()))
            curr = torch.cat([curr, next_tok], dim=1)
            if curr.size(1) > 512:
                curr = curr[:, -512:]

    return {
        "text": tok.decode(out_ids).strip(),
        "backend": f"imf:{ckpt_path}",
    }
