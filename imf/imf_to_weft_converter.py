"""
imf/imf_to_weft_converter.py
============================
Bidirectional companion to `imf/weft_to_imf_converter.py`.
Converts native Interaction Model Foundations (`.imf`) containers into
WEFT (`.weft`, `WEFTMOD\x01`) LittleBit-2 dual-path binary bitboard containers.
"""

import argparse
import math
import os
from pathlib import Path
from typing import Tuple

import numpy as np
import torch

from imf.imf_container import IMFReader
from imf.weft_to_imf_converter import _load_weft_format_module


def pack_bitboard_numpy(bipolar: np.ndarray) -> np.ndarray:
    """
    Packs (N, rank) bipolar signs {<=0 -> 0, >0 -> 1} into (N, ceil(rank/32)) uint32 bitboards.
    Inverse of `unpack_bitboard_numpy`.
    """
    N, rank = bipolar.shape
    num_words = math.ceil(rank / 32)
    bits = (bipolar > 0).astype(np.uint32)
    if num_words * 32 > rank:
        pad = np.zeros((N, num_words * 32 - rank), dtype=np.uint32)
        bits = np.concatenate([bits, pad], axis=1)
    bits_3d = bits.reshape(N, num_words, 32)
    shifts = np.arange(32, dtype=np.uint32)[None, None, :]
    return np.sum(bits_3d << shifts, axis=-1, dtype=np.uint32)


def factorize_matrix_littlebit2(
    w: torch.Tensor,
    rank: int = 32,
    num_paths: int = 2,
    als_iters: int = 3,
) -> list[dict]:
    """
    Factorizes a 2D matrix W (out_features, in_features) into `num_paths`
    LittleBit-2 binary bitboard paths via Dual-SVID residual SVD + alternating
    bipolar sign projection + exact Hadamard-Gram singular scale solve.
    """
    dev = torch.device("cuda") if torch.cuda.is_available() else w.device
    out_f, in_f = w.shape
    r_eff = min(rank, out_f, in_f)
    res = w.detach().to(device=dev, dtype=torch.float32).clone()
    eye_r = torch.eye(r_eff, device=dev, dtype=torch.float32) * 1e-3
    paths = []

    for _ in range(num_paths):
        h = res.pow(2).mean(dim=1).sqrt().clamp(min=1e-6)  # (out_f,)
        r1 = res / h[:, None]
        g = r1.pow(2).mean(dim=0).sqrt().clamp(min=1e-6)   # (in_f,)
        r_norm = r1 / g[None, :]

        u, s, vh = torch.linalg.svd(r_norm, full_matrices=False)
        u_r = u[:, :r_eff]
        v_r = vh[:r_eff, :].T

        ub = torch.where(u_r >= 0, 1.0, -1.0)
        vb = torch.where(v_r >= 0, 1.0, -1.0)

        for _it in range(als_iters):
            # Exact Frobenius least-squares solve for l_scale given non-orthogonal ub, vb
            gram = (ub.T @ ub) * (vb.T @ vb)
            rhs = ((ub.T @ r_norm) * vb.T).sum(dim=-1)
            l_scale = torch.linalg.solve(gram + eye_r, rhs)

            # Alternating bipolar sign refinement
            u_target = (r_norm @ vb) * l_scale[None, :]
            ub = torch.where(u_target >= 0, 1.0, -1.0)
            v_target = (r_norm.T @ ub) * l_scale[None, :]
            vb = torch.where(v_target >= 0, 1.0, -1.0)

        gram = (ub.T @ ub) * (vb.T @ vb)
        rhs = ((ub.T @ r_norm) * vb.T).sum(dim=-1)
        l_scale = torch.linalg.solve(gram + eye_r, rhs)

        # Dual-SVID outer row/col scale least-squares refinement against `res`
        core = (ub * l_scale[None, :]) @ vb.T
        cg = core * g[None, :]
        h = ((res * cg).sum(dim=1) / cg.pow(2).sum(dim=1).clamp(min=1e-8)).clamp(min=1e-6)
        hc = h[:, None] * core
        g = ((res * hc).sum(dim=0) / hc.pow(2).sum(dim=0).clamp(min=1e-8)).clamp(min=1e-6)

        if r_eff < rank:
            pad_r = rank - r_eff
            ub = torch.cat([ub, torch.ones(out_f, pad_r, device=dev)], dim=1)
            vb = torch.cat([vb, torch.ones(in_f, pad_r, device=dev)], dim=1)
            l_scale = torch.cat([l_scale, torch.zeros(pad_r, device=dev)], dim=0)

        w_approx = (h[:, None] * ((ub * l_scale[None, :]) @ vb.T)) * g[None, :]
        res = res - w_approx

        paths.append({
            "u_packed": pack_bitboard_numpy(ub.cpu().numpy()),
            "v_packed": pack_bitboard_numpy(vb.cpu().numpy()),
            "scale_h": h.cpu().numpy().astype(np.float16),
            "scale_l": l_scale.cpu().numpy().astype(np.float16),
            "scale_g": g.cpu().numpy().astype(np.float16),
        })

    return paths


def convert_imf_to_weft(
    imf_path: str,
    weft_path: str,
    rank: int = 32,
    num_paths: int = 2,
    min_2d_dim: int = 16,
) -> Tuple[int, int]:
    """
    Converts an `.imf` model file into a `.weft` LittleBit-2 container.
    2D matrices with both dims >= `min_2d_dim` (excluding embeddings/heads) are
    factorized into sub-bit bitboards; remaining tensors are stored in `dense` FP16.
    Returns (num_subbit_layers, num_dense_tensors).
    """
    os.environ.setdefault("IMF_WEFT_PATH", "/home/akarta/Projects/0.WiP/Weft")
    WeftModelContainer, WeftSubBitLinear = _load_weft_format_module()

    reader = IMFReader(imf_path)
    try:
        cfg = reader.get_config()
        names = reader.list_tensors()
        w_container = WeftModelContainer(metadata={"source_imf": str(imf_path), **cfg})
        n_subbit, n_dense = 0, 0
        consumed = set()

        # Pass 1: Lossless roundtrip for factorized `weft_subbit.<op>.path<p>.*` tensors
        subbit_ops: dict[str, dict[int, dict[str, str]]] = {}
        for name in names:
            if ".path" in name and name.endswith((".u_packed", ".v_packed", ".scale_h", ".scale_l", ".scale_g")):
                rest = name[len("weft_subbit."):] if name.startswith("weft_subbit.") else name
                op_name, tail = rest.split(".path", 1)
                p_str, field = tail.split(".", 1)
                subbit_ops.setdefault(op_name, {}).setdefault(int(p_str), {})[field] = name
                consumed.add(name)

        for op_name, paths_map in subbit_ops.items():
            num_p = len(paths_map)
            u0 = reader.read_tensor(paths_map[0]["u_packed"])
            v0 = reader.read_tensor(paths_map[0]["v_packed"])
            sg0 = reader.read_tensor(paths_map[0]["scale_g"])
            out_f = u0.shape[0]
            in_f = v0.shape[0]
            r_use = sg0.shape[0] if sg0.ndim >= 1 else 16
            bias_name = f"{op_name}.bias"
            has_bias = bias_name in names
            sb = WeftSubBitLinear(in_features=in_f, out_features=out_f, rank=r_use, num_paths=num_p, bias=has_bias)
            for p_idx, fmap in sorted(paths_map.items()):
                sb.u_packed[p_idx].data.copy_(reader.read_tensor(fmap["u_packed"]).to(torch.int32))
                sb.v_packed[p_idx].data.copy_(reader.read_tensor(fmap["v_packed"]).to(torch.int32))
                sb.scale_h[p_idx].data.copy_(reader.read_tensor(fmap["scale_h"]).float())
                t_sl = reader.read_tensor(fmap["scale_l"]).float()
                if t_sl.shape == sb.scale_l[p_idx].shape:
                    sb.scale_l[p_idx].data.copy_(t_sl)
                else:
                    n_cp = min(t_sl.numel(), sb.scale_l[p_idx].numel())
                    sb.scale_l[p_idx].data[:n_cp].copy_(t_sl.reshape(-1)[:n_cp])
                sb.scale_g[p_idx].data.copy_(reader.read_tensor(fmap["scale_g"]).float())
            if has_bias and sb.bias is not None:
                sb.bias.data.copy_(reader.read_tensor(bias_name).float())
                consumed.add(bias_name)
            w_container.add_subbit_linear(op_name, sb)
            for p_idx, fmap in sorted(paths_map.items()):
                t_sl = reader.read_tensor(fmap["scale_l"]).float()
                if t_sl.shape != sb.scale_l[p_idx].shape and op_name in w_container.tensors:
                    w_container.tensors[op_name]["paths"][p_idx]["scale_l"] = t_sl.numpy().astype(np.float16)
            n_subbit += 1

        for name in names:
            if name in consumed:
                continue
            t = reader.read_tensor(name)
            if (
                t.ndim == 2
                and t.shape[0] >= min_2d_dim
                and t.shape[1] >= min_2d_dim
                and "embed" not in name
                and "lm_head" not in name
                and not name.startswith("head.")
                and "_head." not in name
                and "router" not in name
                and "jepa" not in name
            ):
                out_f, in_f = t.shape
                r_use = min(rank, out_f, in_f)
                paths = factorize_matrix_littlebit2(t, rank=r_use, num_paths=num_paths)
                sb = WeftSubBitLinear(in_features=in_f, out_features=out_f, rank=r_use, num_paths=num_paths, bias=False)
                for p in range(num_paths):
                    sb.u_packed[p].data.copy_(torch.from_numpy(paths[p]["u_packed"].astype(np.int32)))
                    sb.v_packed[p].data.copy_(torch.from_numpy(paths[p]["v_packed"].astype(np.int32)))
                    sb.scale_h[p].data.copy_(torch.from_numpy(paths[p]["scale_h"]))
                    sb.scale_l[p].data.copy_(torch.from_numpy(paths[p]["scale_l"]))
                    sb.scale_g[p].data.copy_(torch.from_numpy(paths[p]["scale_g"]))
                op_name = name[:-7] if name.endswith(".weight") else name
                w_container.add_subbit_linear(op_name, sb)
                n_subbit += 1
            else:
                w_container.dense[name] = t.detach().cpu().float().numpy().astype(np.float16)
                n_dense += 1
    finally:
        reader.close()

    Path(weft_path).parent.mkdir(parents=True, exist_ok=True)
    w_container.save(str(weft_path))
    return n_subbit, n_dense


def main() -> None:
    ap = argparse.ArgumentParser(description="Convert .imf model container to .weft sub-bit container")
    ap.add_argument("imf_input", help="Input .imf file path")
    ap.add_argument("weft_output", help="Output .weft file path")
    ap.add_argument("--rank", type=int, default=32)
    ap.add_argument("--paths", type=int, default=2)
    args = ap.parse_args()
    ns, nd = convert_imf_to_weft(args.imf_input, args.weft_output, rank=args.rank, num_paths=args.paths)
    print(f"[+] Converted {args.imf_input} -> {args.weft_output} ({ns} sub-bit bitboards, {nd} dense FP16)")


if __name__ == "__main__":
    main()
