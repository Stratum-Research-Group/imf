"""
imf/mor_weft_bridge.py
======================
Bidirectional serialization bridge between `IMFMultiHeadLM` PyTorch checkpoints (`.pt`),
native IMF binary containers (`.imf`), and WEFT LittleBit-2 sub-bit containers (`.weft`).

Preserves all Mixture-of-Recursions (MoR) & SAVG architectural flags (`qk_norm`,
`recursion_embed`, `layerscale_init`, `causal_conv`, `conv_kernel_size`, `swiglu`,
`rmsnorm`, `tie_embeddings`, `rope`, `mtp_steps`, `out_gate`, `v_residual`, `wy_chunked`,
`decoupled_write`, `per_token_gamma`, `erase`, `preset`) and `tokenizer_meta` (`CodeBPE`,
`BPE`, or `CharTokenizer`).
"""

from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path
from typing import Any, Dict, Tuple

import torch

from imf.imf_container import (
    ENCODING_BFLOAT16,
    ENCODING_FLOAT16_SCALES,
    ENCODING_FLOAT32,
    IMFReader,
    IMFWriter,
)
from imf.imf_to_weft_converter import convert_imf_to_weft
from imf.weft_to_imf_converter import convert_weft_to_imf, reconstruct_weight_matrix

_MOR_CONFIG_KEYS = (
    "vocab_size",
    "bpe_vocab_size",
    "d_model",
    "num_heads",
    "n_layers",
    "preset",
    "per_token_gamma",
    "erase",
    "mor_recursions",
    "cross_layer_kv",
    "causal_conv",
    "conv_kernel_size",
    "swiglu",
    "rmsnorm",
    "qk_norm",
    "recursion_embed",
    "layerscale_init",
    "tie_embeddings",
    "rope",
    "mtp_steps",
    "out_gate",
    "v_residual",
    "wy_chunked",
    "decoupled_write",
    "cayley_heads",
    "cayley_d_head",
    "cayley_every",
    "local_attn_window",
    "local_attn_heads",
    "local_attn_every",
    "val_ppl",
    "train_loss",
    "pca_effective_rank",
    "mor_gate_means",
    "tokenizer_meta",
)


def _import_imf_multihead_lm():
    train_dir = str(Path(__file__).resolve().parents[1] / "scripts" / "training")
    if train_dir not in sys.path:
        sys.path.insert(0, train_dir)
    from train_imf_corpus import IMFMultiHeadLM
    return IMFMultiHeadLM


def export_mor_pt_to_imf(
    pt_path: str | Path,
    imf_path: str | Path,
    tensor_dtype: torch.dtype = torch.float16,
    version: int = 2,
) -> Dict[str, Any]:
    """Converts an `IMFMultiHeadLM` `.pt` checkpoint into a compact `.imf` container."""
    ckpt = torch.load(pt_path, map_location="cpu", weights_only=False)
    state_dict = ckpt["model_state"]
    tie_emb = bool(ckpt.get("tie_embeddings", True))

    cfg: Dict[str, Any] = {"arch": "IMFMultiHeadLM"}
    for k in _MOR_CONFIG_KEYS:
        if k in ckpt:
            val = ckpt[k]
            if isinstance(val, torch.Tensor):
                val = val.tolist()
            cfg[k] = val

    enc = (
        ENCODING_FLOAT16_SCALES
        if tensor_dtype == torch.float16
        else (ENCODING_BFLOAT16 if tensor_dtype == torch.bfloat16 else ENCODING_FLOAT32)
    )
    Path(imf_path).parent.mkdir(parents=True, exist_ok=True)
    writer = IMFWriter(str(imf_path), model_config=cfg, version=version)
    for name, ten in state_dict.items():
        if tie_emb and name == "head.weight":
            continue
        t_out = ten.detach().cpu()
        if t_out.is_floating_point():
            t_out = t_out.to(tensor_dtype)
        writer.add_tensor(name, t_out, encoding=enc)
    writer.write()
    return cfg


def build_mor_model_from_config(cfg: Dict[str, Any], device: str | torch.device = "cpu"):
    """Instantiates `IMFMultiHeadLM` with all persisted MoR & SAVG flags from container metadata."""
    IMFMultiHeadLM = _import_imf_multihead_lm()
    model = IMFMultiHeadLM(
        vocab_size=int(cfg.get("vocab_size", 65)),
        d_model=int(cfg.get("d_model", 128)),
        num_heads=int(cfg.get("num_heads", 4)),
        n_layers=int(cfg.get("n_layers", 3)),
        preset=str(cfg.get("preset", "decayotton_orthoplex")),
        per_token_gamma=bool(cfg.get("per_token_gamma", False)),
        erase=bool(cfg.get("erase", False)),
        mor_recursions=int(cfg.get("mor_recursions", 1)),
        cross_layer_kv=bool(cfg.get("cross_layer_kv", False)),
        causal_conv=bool(cfg.get("causal_conv", False)),
        conv_kernel_size=int(cfg.get("conv_kernel_size", 4)),
        swiglu=bool(cfg.get("swiglu", False)),
        rmsnorm=bool(cfg.get("rmsnorm", False)),
        qk_norm=bool(cfg.get("qk_norm", False)),
        recursion_embed=bool(cfg.get("recursion_embed", False)),
        layerscale_init=float(cfg.get("layerscale_init", 0.0)),
        tie_embeddings=bool(cfg.get("tie_embeddings", True)),
        rope=bool(cfg.get("rope", False)),
        mtp_steps=int(cfg.get("mtp_steps", 1)),
        out_gate=bool(cfg.get("out_gate", False)),
        v_residual=bool(cfg.get("v_residual", False)),
        wy_chunked=bool(cfg.get("wy_chunked", False)),
        decoupled_write=bool(cfg.get("decoupled_write", False)),
        cayley_heads=int(cfg.get("cayley_heads", 0)),
        cayley_d_head=int(cfg.get("cayley_d_head", 8)),
        cayley_every=int(cfg.get("cayley_every", 1)),
        local_attn_window=int(cfg.get("local_attn_window", 0)),
        local_attn_heads=int(cfg.get("local_attn_heads", 0)),
        local_attn_every=int(cfg.get("local_attn_every", 1)),
    )
    return model.to(device)


def load_mor_from_imf(
    imf_path: str | Path,
    device: str | torch.device = "cpu",
) -> Tuple[torch.nn.Module, Dict[str, Any]]:
    """
    Loads an `IMFMultiHeadLM` (plus `tokenizer_meta` & config) from an `.imf` container.
    Supports both dense/reconstructed `.imf` and factorized `LittleBit-2` `.imf` containers.
    """
    reader = IMFReader(str(imf_path))
    try:
        cfg = reader.get_config()
        names = set(reader.list_tensors())
        model = build_mor_model_from_config(cfg, device="cpu")
        sd = model.state_dict()
        loaded: Dict[str, torch.Tensor] = {}

        # Reconstruct any factorized LittleBit-2 ops (`<op>.path<p>.u_packed` or `weft_subbit.<op>.path<p>.*`)
        subbit_ops: Dict[str, Dict[int, Dict[str, Any]]] = {}
        consumed = set()
        for name in names:
            if ".path" in name and name.endswith((".u_packed", ".v_packed", ".scale_h", ".scale_l", ".scale_g")):
                rest = name[len("weft_subbit."):] if name.startswith("weft_subbit.") else name
                op_name, tail = rest.split(".path", 1)
                p_str, field = tail.split(".", 1)
                subbit_ops.setdefault(op_name, {}).setdefault(int(p_str), {})[field] = reader.read_tensor(name).numpy()
                consumed.add(name)

        for op_name, pmap in subbit_ops.items():
            w_key = op_name if op_name in sd else f"{op_name}.weight"
            if w_key in sd:
                out_f, in_f = sd[w_key].shape
                rank = int(pmap[0]["scale_l"].shape[0])
                tdata = {
                    "out_features": out_f,
                    "in_features": in_f,
                    "rank": rank,
                    "num_paths": len(pmap),
                    "paths": [pmap[p] for p in sorted(pmap.keys())],
                }
                loaded[w_key] = reconstruct_weight_matrix(tdata, dtype=sd[w_key].dtype)

        for name in names:
            if name in consumed:
                continue
            if name in sd:
                loaded[name] = reader.read_tensor(name).to(sd[name].dtype)

        if bool(cfg.get("tie_embeddings", True)) and "tok_embed.weight" in loaded and "head.weight" in sd:
            loaded["head.weight"] = loaded["tok_embed.weight"]

        model.load_state_dict(loaded, strict=True)
        if bool(cfg.get("tie_embeddings", True)):
            model.head.weight = model.tok_embed.weight
    finally:
        reader.close()

    return model.to(device), cfg


def convert_mor_pt_to_weft(
    pt_path: str | Path,
    weft_path: str | Path,
    rank: int = 64,
    num_paths: int = 2,
    min_2d_dim: int = 32,
) -> Tuple[int, int]:
    """Exports an `IMFMultiHeadLM` `.pt` checkpoint directly to a `.weft` LittleBit-2 container."""
    os.environ.setdefault("IMF_WEFT_PATH", "/home/akarta/Projects/0.WiP/Weft")
    with tempfile.TemporaryDirectory() as td:
        tmp_imf = Path(td) / "bridge.imf"
        export_mor_pt_to_imf(pt_path, tmp_imf, tensor_dtype=torch.float16)
        return convert_imf_to_weft(str(tmp_imf), str(weft_path), rank=rank, num_paths=num_paths, min_2d_dim=min_2d_dim)


def load_mor_from_weft(
    weft_path: str | Path,
    device: str | torch.device = "cpu",
    mode: str = "reconstructed",
) -> Tuple[torch.nn.Module, Dict[str, Any]]:
    """Loads an `IMFMultiHeadLM` (and its full MoR/tokenizer metadata) from a `.weft` container."""
    os.environ.setdefault("IMF_WEFT_PATH", "/home/akarta/Projects/0.WiP/Weft")
    with tempfile.TemporaryDirectory() as td:
        tmp_imf = Path(td) / "reloaded.imf"
        convert_weft_to_imf(str(weft_path), str(tmp_imf), mode=mode)
        return load_mor_from_imf(tmp_imf, device=device)
