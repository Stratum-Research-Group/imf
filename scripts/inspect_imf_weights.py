#!/usr/bin/env python3
"""
scripts/inspect_imf_weights.py

Weight-Space Diagnostic & Surgical Repair CLI for `.imf` v1/v2 containers.
Inspired by Weight-Space Programming (WSP) research:
- Takehi, Teoh, Zhang, & Khattab (2026), "Sparks of Weight-Space Programming"
- Marasini, Khadka, & Rahimi (2026), "WeightBench" (arXiv:2611.18553)
- Aluguvelly (2026), "Weight Space Programming for Vision Language Model Repair" (arXiv:2611.23615)
- Faro, Lopardo, Miele, Lucchi, & Bogunovic (2026), "Bench the Weights" (arXiv:2611.37936)
"""

import argparse
import json
from typing import Any, Dict

import torch
from imf.imf_container import ENCODING_FLOAT16_SCALES, IMFReader, IMFWriter


def inspect_imf_weights(imf_path: str, repair_out: str = "") -> Dict[str, Any]:
    reader = IMFReader(imf_path)
    anomalies = []
    repaired_tensors: Dict[str, torch.Tensor] = {}
    try:
        names = reader.list_tensors()
        for name in names:
            t = reader.read_tensor(name, device="cpu")
            if t.is_floating_point():
                tf = t.float()
                has_nan = bool(torch.isnan(tf).any().item())
                has_inf = bool(torch.isinf(tf).any().item())
                skew_err = 0.0
                row_outlier = False
                dead_centroid = False
                if "raw_omega" in name and tf.ndim == 3 and tf.size(-1) == tf.size(-2):
                    skew_err = float((tf + tf.transpose(-1, -2)).abs().max().item())
                if tf.ndim == 2 and tf.size(0) >= 4 and "centroids" not in name:
                    row_norms = torch.linalg.vector_norm(tf, dim=-1)
                    med = float(row_norms.median().item())
                    if med > 1e-8 and float(row_norms.max().item()) > 8.0 * med:
                        row_outlier = True
                if "centroids" in name and tf.ndim == 2 and tf.size(0) >= 2:
                    cn = torch.nn.functional.normalize(tf, dim=-1, eps=1e-6)
                    sim = cn @ cn.T
                    sim.fill_diagonal_(0.0)
                    if float(sim.max().item()) > 0.995:
                        dead_centroid = True
                if has_nan or has_inf or skew_err > 1e-4 or row_outlier or dead_centroid:
                    anomalies.append({
                        "tensor": name,
                        "nan": has_nan,
                        "inf": has_inf,
                        "skew_err": skew_err,
                        "row_outlier": row_outlier,
                        "dead_centroid": dead_centroid,
                    })
                if repair_out:
                    clean = torch.nan_to_num(tf, nan=0.0, posinf=1.0, neginf=-1.0)
                    if "raw_omega" in name and clean.ndim == 3 and clean.size(-1) == clean.size(-2):
                        clean = 0.5 * (clean - clean.transpose(-1, -2))
                    repaired_tensors[name] = clean.to(t.dtype)
            elif repair_out:
                repaired_tensors[name] = t

        cfg = reader.get_config()
        ver = reader.version
    finally:
        reader.close()

    if repair_out:
        w = IMFWriter(repair_out, model_config=cfg, version=ver)
        for k, v in repaired_tensors.items():
            w.add_tensor(k, v, encoding=ENCODING_FLOAT16_SCALES)
        w.write()

    return {
        "path": imf_path,
        "version": ver,
        "tensor_count": len(names),
        "anomaly_count": len(anomalies),
        "anomalies": anomalies,
        "repaired_out": repair_out or None,
    }


def main() -> None:
    ap = argparse.ArgumentParser(description="Inspect and surgically repair .imf weights.")
    ap.add_argument("imf_path", help="Input .imf container path")
    ap.add_argument("--repair-out", default="", help="Optional output .imf path for repaired weights")
    args = ap.parse_args()
    print(json.dumps(inspect_imf_weights(args.imf_path, repair_out=args.repair_out), indent=2))


if __name__ == "__main__":
    main()


def emeans_revive_dead_centroids(centroids: torch.Tensor, counts: torch.Tensor) -> torch.Tensor:
    """Revive dead/empty Voronoi centroids by splitting the largest active cluster (e-means, arXiv:2611.09501)."""
    out = centroids.clone()
    dead = (counts <= 0).nonzero(as_tuple=False).flatten()
    if dead.numel() == 0:
        return out
    top_idx = int(counts.argmax().item())
    eps = 1e-3 * out[top_idx].norm().clamp(min=1e-6)
    for d_idx in dead.tolist():
        out[d_idx] = out[top_idx] + eps * torch.randn_like(out[top_idx])
    return out
