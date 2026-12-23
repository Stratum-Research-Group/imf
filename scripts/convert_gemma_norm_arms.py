"""
Convert google/gemma-4-E2B-it into three controlled .weft containers using the
current Weft converter, differing ONLY in how 1D norm scales are handled:
  - Arm 2: norms kept (1D norm tensors stored in .dense)
  - Arm 3/4 (controlled): norms dropped (1D norm tensors omitted)
  - Arm 5: norms folded (W' = W * diag(s) folded into following linear layer)
"""

import sys
import json
import time
import torch
from safetensors import safe_open

sys.path.insert(0, "../Weft")
from weft.converter import factorize_linear_layer
from weft.format import WeftModelContainer


HF_DIR = "/run/media/akarta/AI/models/gemma-4-E2B-it"
SF_PATH = f"{HF_DIR}/model.safetensors"


def load_hf_tensors():
    tensors = {}
    with safe_open(SF_PATH, framework="pt", device="cpu") as f:
        for k in f.keys():
            # Focus on language_model weights + norms + embed_tokens
            if k.startswith("model.language_model.") or k in ("lm_head.weight", "model.embed_tokens.weight"):
                clean_k = k.replace("model.language_model.", "model.")
                tensors[clean_k] = f.get_tensor(k)
    return tensors


def build_weft(tensors: dict, mode: str, out_path: str, rank: int = 64):
    t0 = time.time()
    print(f"[*] Building {mode} -> {out_path}")
    work = {k: v.clone() for k, v in tensors.items()}

    if mode == "norms_folded":
        # Fold input_layernorm into q/k/v_proj, post_attention_layernorm into gate/up_proj, model.norm into lm_head
        for k in list(work.keys()):
            if k.endswith(".input_layernorm.weight"):
                prefix = k[: -len(".input_layernorm.weight")]
                s = work[k].float()
                for proj in ("self_attn.q_proj.weight", "self_attn.k_proj.weight", "self_attn.v_proj.weight"):
                    pk = f"{prefix}.{proj}"
                    if pk in work:
                        work[pk] = (work[pk].float() * s.unsqueeze(0)).to(work[pk].dtype)
            elif k.endswith(".post_attention_layernorm.weight"):
                prefix = k[: -len(".post_attention_layernorm.weight")]
                s = work[k].float()
                for proj in ("mlp.gate_proj.weight", "mlp.up_proj.weight"):
                    pk = f"{prefix}.{proj}"
                    if pk in work:
                        work[pk] = (work[pk].float() * s.unsqueeze(0)).to(work[pk].dtype)
            elif k == "model.norm.weight":
                s = work[k].float()
                head_k = "lm_head.weight" if "lm_head.weight" in work else "model.embed_tokens.weight"
                if head_k in work:
                    work[head_k] = (work[head_k].float() * s.unsqueeze(0)).to(work[head_k].dtype)

    container = WeftModelContainer(metadata={"repo_id": "google/gemma-4-E2B-it", "norm_mode": mode, "base_rank": rank})
    num_2d = 0
    num_1d = 0
    for name, t in work.items():
        if t.dim() == 2 and "embed_tokens" not in name and "lm_head" not in name and min(t.shape) >= 64:
            subbit = factorize_linear_layer(t, base_rank=rank, adaptive_rank=False, num_paths=1, itq_iterations=3)
            container.add_subbit_linear(name, subbit)
            num_2d += 1
        elif t.dim() == 2 and ("embed_tokens" in name or "lm_head" in name):
            container.add_dense_tensor(name, t.to(torch.float16))
        elif t.dim() == 1:
            if mode == "norms_kept":
                container.add_dense_tensor(name, t.to(torch.float16))
                num_1d += 1
            # norms_dropped and norms_folded omit 1D norm tensors

    container.save(out_path)
    print(f"[✓] Saved {out_path} in {time.time()-t0:.1f}s (2D={num_2d}, 1D_norms={num_1d})")


def main():
    tensors = load_hf_tensors()
    print(f"Loaded {len(tensors)} language_model tensors from {SF_PATH}")
    build_weft(tensors, "norms_kept", "checkpoints/gemma_4_e2b_arm2_norms_kept.weft")
    build_weft(tensors, "norms_dropped", "checkpoints/gemma_4_e2b_arm3_norms_dropped.weft")
    build_weft(tensors, "norms_folded", "checkpoints/gemma_4_e2b_arm5_norms_folded.weft")


if __name__ == "__main__":
    main()
