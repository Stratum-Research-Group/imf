#!/usr/bin/env python3
"""
Vol IV expansion, experiment 1: reproduce the exact algorithm of
csrc/fused_blackwell_bit_attention.cu (IMF @ d35ba310) on CPU in float32
and check it against a reference masked-softmax attention. Also compute
the kernel's global-memory traffic model analytically.

The .cu implements, per (batch b, query q):
  pass 1: max_score = max over k<=q of (q . K[k]) * scale
  pass 2: out = sum_k exp(score_k - max) * V[k] / sum_k exp(score_k - max)
This is textbook causal softmax attention, computed with two full re-reads
of K per query.
"""
import json
import torch

torch.manual_seed(0)
HEAD_DIM = 32  # matches #define HEAD_DIM 32


def cu_algorithm(Q, K, V, scale):
    """Line-for-line port of fused_blackwell_bit_attention_kernel."""
    batch, seq_len, d = Q.shape
    out = torch.zeros_like(Q)
    for b in range(batch):
        for q_idx in range(seq_len):
            q_local = Q[b, q_idx]
            max_score = -1e20
            for k_idx in range(q_idx + 1):
                score = float((q_local * K[b, k_idx]).sum()) * scale
                if score > max_score:
                    max_score = score
            sum_exp = 0.0
            out_accum = torch.zeros(d)
            for k_idx in range(q_idx + 1):
                score = float((q_local * K[b, k_idx]).sum()) * scale
                score = torch.exp(torch.tensor(score - max_score)).item()
                sum_exp += score
                out_accum += score * V[b, k_idx]
            inv_sum = (1.0 / sum_exp) if sum_exp > 1e-6 else 0.0
            out[b, q_idx] = out_accum * inv_sum
    return out


def reference_attention(Q, K, V, scale):
    seq_len = Q.shape[1]
    scores = torch.einsum("bqd,bkd->bqk", Q, K) * scale
    mask = torch.triu(torch.ones(seq_len, seq_len, dtype=torch.bool), diagonal=1)
    scores = scores.masked_fill(mask, float("-inf"))
    return torch.softmax(scores, dim=-1) @ V


def traffic_model(seq_lens, batch=1, d=HEAD_DIM, bytes_per_float=4):
    """Bytes the .cu algorithm moves, counting only Q/K/V/Out traffic:
    per query q: read q (d), read K twice (2*(q+1)*d), read V once
    ((q+1)*d), write out (d)."""
    rows = []
    for n in seq_lens:
        q_bytes = batch * n * d * bytes_per_float
        k_bytes = batch * 2 * (n * (n + 1) // 2) * d * bytes_per_float
        v_bytes = batch * (n * (n + 1) // 2) * d * bytes_per_float
        out_bytes = batch * n * d * bytes_per_float
        flops = batch * 2 * 2 * (n * (n + 1) // 2) * d  # two score passes, dot products
        flops += batch * 2 * (n * (n + 1) // 2) * d      # V accumulation
        total = q_bytes + k_bytes + v_bytes + out_bytes
        rows.append({
            "seq_len": n,
            "bytes_moved": total,
            "flops": flops,
            "source_level_flop_per_byte_no_reuse": round(flops / total, 3),
        })
    return rows


results = {
    "record_type": "captured run output (not committed to any repository)",
    "environment": "CPU-only test environment, torch " + torch.__version__,
    "source": "csrc/fused_blackwell_bit_attention.cu @ d35ba310",
    "scope": "CPU float32 port agrees with reference on tested cases only; "
             "CUDA indexing, compilation, races, bounds and device numerical "
             "behavior are untested",
    "traffic_model_assumptions": "source-level load/store counts under a "
             "no-reuse assumption (no cache, register, or compiler reuse); "
             "these are NOT measured HBM traffic and establish no bottleneck",
    "correctness": [], "source_level_load_model": traffic_model([512, 2048, 8192, 32768])}

for seq_len in (64, 128, 256):
    Q = torch.randn(1, seq_len, HEAD_DIM)
    K = torch.randn(1, seq_len, HEAD_DIM)
    V = torch.randn(1, seq_len, HEAD_DIM)
    scale = 1.0 / (HEAD_DIM ** 0.5)
    got = cu_algorithm(Q, K, V, scale)
    want = reference_attention(Q, K, V, scale)
    results["correctness"].append({
        "seq_len": seq_len,
        "max_abs_diff_vs_reference": float((got - want).abs().max()),
    })

print(json.dumps(results, indent=1))
