#!/usr/bin/env python3
"""
Real-Checkpoint .imf -> .weft LittleBit-2 Conversion & Fidelity Benchmark
=========================================================================
Converts trained `checkpoints/imf_nextgen_clutch_512d_v2.imf` (`228.41 MB`, `4.59` PPL)
into `.weft` LittleBit-2 containers across `(rank, num_paths)` configurations,
measures `.weft` disk size, weight cosine similarity, reconstructed validation PPL,
and verifies live `/v1/clutch/bridge` serving on `imf-512d-weft-lb2`.
"""

import json
import math
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import torch
import torch.nn.functional as F
from fastapi.testclient import TestClient

from imf.imf_container import IMFReader
from imf.imf_to_weft_converter import convert_imf_to_weft
from imf.nextgen_polytope_lm import IMFNextGenPolytopeLM
from imf.weft_to_imf_converter import convert_weft_to_imf
from scripts.serve_openai_compatible_api import app


def eval_val_ppl(model: IMFNextGenPolytopeLM, val_tokens: torch.Tensor, device: torch.device) -> float:
    model.eval()
    B, T = 8, 128
    losses = []
    with torch.no_grad():
        torch.manual_seed(1234)
        for _ in range(10):
            high = val_tokens.size(0) - T - 1
            ix = torch.randint(0, high, (B,))
            vx = torch.stack([val_tokens[i : i + T] for i in ix]).to(device)
            vy = torch.stack([val_tokens[i + 1 : i + T + 1] for i in ix]).to(device)
            with torch.amp.autocast(device_type=device.type, dtype=torch.bfloat16, enabled=(device.type == "cuda")):
                _, m = model(vx, targets=vy)
            losses.append(float(m["ce_loss"]))
    return math.exp(min(sum(losses) / len(losses), 20.0))


def main() -> None:
    src_imf = Path("checkpoints/imf_nextgen_clutch_512d_v2.imf")
    out_weft = Path("checkpoints/imf_nextgen_clutch_512d_lb2.weft")
    src_mb = src_imf.stat().st_size / (1024 * 1024)

    tokens = torch.load("data/frontier_corpus/frontier_technical_tokens_4k.pt", map_location="cpu", weights_only=True).long()[:2_000_000]
    val_tokens = tokens[int(tokens.numel() * 0.9) :]
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

    reader = IMFReader(str(src_imf))
    try:
        orig_tensors = {k: reader.read_tensor(k).float() for k in reader.list_tensors()}
    finally:
        reader.close()

    base_model = IMFNextGenPolytopeLM.from_imf_checkpoint(str(src_imf), device=device)
    base_ppl = eval_val_ppl(base_model, val_tokens, device)
    del base_model

    results = []
    configs = [
        (64, 2, False),
        (128, 4, False),
        (256, 6, True),
    ]
    for rank, paths, keep_file in configs:
        with tempfile.TemporaryDirectory() as td:
            weft_p = out_weft if keep_file else (Path(td) / f"m_r{rank}_p{paths}.weft")
            recon_imf = Path(td) / f"recon_r{rank}_p{paths}.imf"
            n_sb, n_dn = convert_imf_to_weft(str(src_imf), str(weft_p), rank=rank, num_paths=paths, min_2d_dim=32)
            weft_mb = weft_p.stat().st_size / (1024 * 1024)
            convert_weft_to_imf(str(weft_p), str(recon_imf), mode="reconstructed", target_dtype=torch.float16)

            r_rec = IMFReader(str(recon_imf))
            try:
                rec_tensors = {k: r_rec.read_tensor(k).float() for k in r_rec.list_tensors()}
            finally:
                r_rec.close()

            cos_sims = []
            for k, v_orig in orig_tensors.items():
                if (
                    v_orig.ndim == 2
                    and v_orig.shape[0] >= 32
                    and v_orig.shape[1] >= 32
                    and "embed" not in k
                    and "router" not in k
                    and "jepa" not in k
                ):
                    v_rec = rec_tensors[k]
                    cos = float(F.cosine_similarity(v_orig.reshape(1, -1), v_rec.reshape(1, -1)).item())
                    cos_sims.append(cos)
            mean_cos = sum(cos_sims) / max(1, len(cos_sims))

            rec_model = IMFNextGenPolytopeLM.from_imf_checkpoint(str(recon_imf), device=device)
            rec_ppl = eval_val_ppl(rec_model, val_tokens, device)
            del rec_model

            row = {
                "rank": rank,
                "num_paths": paths,
                "subbit_layers": n_sb,
                "dense_tensors": n_dn,
                "weft_mb": round(weft_mb, 2),
                "compression_vs_imf": round(src_mb / weft_mb, 2),
                "mean_cosine_sim": round(mean_cos, 4),
                "recon_val_ppl": round(rec_ppl, 2),
            }
            results.append(row)
            print(
                f"[rank={rank:3d}, paths={paths}] {weft_mb:6.2f} MB ({src_mb/weft_mb:.2f}x vs {src_mb:.1f} MB) | "
                f"mean_cos={mean_cos:.4f} | val_ppl={rec_ppl:.2f} (teacher={base_ppl:.2f})"
            )

    client = TestClient(app)
    resp = client.post(
        "/v1/clutch/bridge",
        json={"d_low": 8, "d_high": 24, "seq_len": 8, "weft_model_id": "imf-512d-weft-lb2"},
    )
    assert resp.status_code == 200, f"Bridge failed: {resp.text}"
    bridge_body = resp.json()
    print(f"[PASS] /v1/clutch/bridge served imf-512d-weft-lb2 (max_norm_drift={bridge_body['max_norm_drift']:.2e})")

    report_path = Path("benchmark_results/imf_to_weft_512d_fidelity.json")
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(
        json.dumps({"source_imf": str(src_imf), "source_mb": round(src_mb, 2), "teacher_val_ppl": round(base_ppl, 2), "sweeps": results}, indent=2)
    )


if __name__ == "__main__":
    main()
