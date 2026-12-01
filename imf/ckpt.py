"""
imf/ckpt.py

Standardized Checkpoint Loading & Architecture Inspection Utility.
Provides strict, fail-fast model loading with cryptographic hashing,
size verification, and exact parameter reporting.
"""

import os
import sys
import hashlib
from pathlib import Path
from typing import Dict, Any, Tuple, Optional
import torch


def compute_sha256(filepath: str) -> str:
    h = hashlib.sha256()
    with open(filepath, "rb") as f:
        while chunk := f.read(1024 * 1024):
            h.update(chunk)
    return h.hexdigest()


def load_checkpoint(
    ckpt_path: str,
    model: torch.nn.Module,
    device: str = "cpu",
    strict: bool = True,
    allow_unsafe_pickle: bool = False,
) -> Tuple[torch.nn.Module, Dict[str, Any]]:
    """
    Loads a PyTorch or .imf checkpoint into a model with strict invariant checks.
    Fails fast with a clear error if the checkpoint path does not exist.
    Prints parameter count, file size, and SHA-256 hash at startup.
    """
    if not os.path.exists(ckpt_path):
        raise FileNotFoundError(
            f"[-] Critical Error: IMF checkpoint file not found at '{ckpt_path}'. "
            f"Please verify file path or consult checkpoints/README.md."
        )

    file_size_bytes = os.path.getsize(ckpt_path)
    file_size_mb = file_size_bytes / (1024 * 1024)
    sha256_digest = compute_sha256(ckpt_path)
    param_count = sum(p.numel() for p in model.parameters())

    print(
        f"[*] Loading checkpoint: {ckpt_path}\n"
        f"    • Parameter Count: {param_count:,} ({param_count / 1e6:.2f}M params)\n"
        f"    • File Size:       {file_size_mb:.2f} MB ({file_size_bytes:,} bytes)\n"
        f"    • SHA-256 Digest:  {sha256_digest}"
    )

    if ckpt_path.endswith(".imf"):
        from imf.imf_model_loader import load_imf_state_dict
        state_dict = load_imf_state_dict(ckpt_path, device=device)
    else:
        state_dict = torch.load(ckpt_path, map_location=device, weights_only=not allow_unsafe_pickle)
        if isinstance(state_dict, dict) and "model_state" in state_dict:
            state_dict = state_dict["model_state"]
        elif isinstance(state_dict, dict) and "model" in state_dict and isinstance(state_dict["model"], dict):
            state_dict = state_dict["model"]

    # Align position embeddings if sequence length differs
    if "pos_embed" in state_dict and hasattr(model, "pos_embed"):
        if state_dict["pos_embed"].shape != model.pos_embed.shape:
            import torch.nn.functional as F
            ckpt_pos = state_dict["pos_embed"].permute(0, 2, 1)
            interp_pos = F.interpolate(
                ckpt_pos, size=model.pos_embed.shape[1], mode="linear", align_corners=False
            ).permute(0, 2, 1)
            state_dict["pos_embed"] = interp_pos

    try:
        res = model.load_state_dict(state_dict, strict=strict)
    except RuntimeError as err:
        raise RuntimeError(f"Strict load_state_dict failed for {ckpt_path}: {err}") from err

    if not strict and hasattr(res, "unexpected_keys") and res.unexpected_keys:
        raise RuntimeError(f"Key mismatch! Unexpected keys: {res.unexpected_keys}")
    if not strict and hasattr(res, "missing_keys") and res.missing_keys:
        print(f"[!] Warning: Loaded with non-fatal missing keys: {res.missing_keys}")

    model.eval()
    meta = {
        "path": ckpt_path,
        "param_count": param_count,
        "size_bytes": file_size_bytes,
        "sha256": sha256_digest,
    }
    return model, meta
