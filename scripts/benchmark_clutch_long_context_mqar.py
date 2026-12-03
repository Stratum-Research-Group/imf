#!/usr/bin/env python3
"""
Long-Context MQAR Benchmark: NoClutch vs. SymplecticClutch (Padé-2, Low-Rank)
=============================================================================
Evaluates Multi-Query Associative Recall (MQAR) at T=258 (32 KV pairs + 32 queries)
comparing uncoupled `IMFNextGenPolytopeLM` vs. `use_symplectic_clutch=True`
with `solver_mode="pade2"` and `coupling_rank=8`.
"""

import json
import time
from pathlib import Path

import torch
import torch.nn.functional as F

from imf.nextgen_polytope_lm import IMFNextGenPolytopeLM


def make_mqar_batch(batch_size: int = 16, num_pairs: int = 32, vocab_size: int = 128, device: str = "cuda"):
    """
    Sequence: [k1, v1, ..., kP, vP, SEP, q1, ..., qP] -> predict [v1', ..., vP'] at query positions.
    Total length = 2*P + 1 + P = 3*P + 1 (for P=32, T=97; for P=64, T=193; for P=96, T=289).
    """
    keys = torch.stack([torch.randperm(vocab_size - 1)[:num_pairs] + 1 for _ in range(batch_size)])
    vals = torch.randint(1, vocab_size, (batch_size, num_pairs))
    q_perm = torch.stack([torch.randperm(num_pairs) for _ in range(batch_size)])

    kv_seq = torch.stack([keys, vals], dim=-1).reshape(batch_size, 2 * num_pairs)
    sep = torch.zeros(batch_size, 1, dtype=torch.long)
    q_toks = torch.gather(keys, 1, q_perm)
    targets = torch.gather(vals, 1, q_perm)

    x = torch.cat([kv_seq, sep, q_toks], dim=1).to(device)
    return x, targets.to(device), 2 * num_pairs + 1


def run_arm(use_clutch: bool, steps: int = 200, num_pairs: int = 64) -> dict:
    device = "cuda" if torch.cuda.is_available() else "cpu"
    torch.manual_seed(42)
    model = IMFNextGenPolytopeLM(
        vocab_size=128,
        d_model=128,
        num_layers=3,
        num_heads=4,
        num_experts=4,
        top_k=2,
        use_symplectic_clutch=use_clutch,
        inter_layer_clutch=use_clutch,
        clutch_solver_mode="pade2",
        clutch_rank=8,
        clutch_dilations=(0, 4, 16, 64) if use_clutch else None,
        use_sym2_memory=use_clutch,
    ).to(device)
    opt = torch.optim.AdamW(model.parameters(), lr=3e-3, weight_decay=1e-2)

    t0 = time.perf_counter()
    for _ in range(steps):
        xb, yb, q_start = make_mqar_batch(batch_size=16, num_pairs=num_pairs, vocab_size=128, device=device)
        with torch.amp.autocast(device_type=device, dtype=torch.bfloat16, enabled=(device == "cuda")):
            logits, metrics = model(xb)
            q_logits = logits[:, q_start - 1 : -1, :]  # predict each query's value
            loss = F.cross_entropy(q_logits.reshape(-1, 128), yb.reshape(-1)) + metrics["aux_loss"]
        opt.zero_grad()
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        opt.step()
    elapsed = time.perf_counter() - t0

    model.eval()
    torch.manual_seed(999)
    accs = []
    losses = []
    with torch.no_grad():
        for _ in range(16):
            xb, yb, q_start = make_mqar_batch(batch_size=16, num_pairs=num_pairs, vocab_size=128, device=device)
            logits, _ = model(xb)
            q_logits = logits[:, q_start - 1 : -1, :]
            losses.append(float(F.cross_entropy(q_logits.reshape(-1, 128), yb.reshape(-1))))
            accs.append(float((q_logits.argmax(dim=-1) == yb).float().mean()))

    return {
        "use_clutch": use_clutch,
        "seq_len": 3 * num_pairs + 1,
        "eval_acc": round(sum(accs) / len(accs), 4),
        "eval_loss": round(sum(losses) / len(losses), 4),
        "train_sec": round(elapsed, 2),
        "device": device,
    }


def main() -> None:
    res_no = run_arm(False, steps=1200, num_pairs=8)
    res_yes = run_arm(True, steps=1200, num_pairs=8)
    print(f"[MQAR NoClutch  ] T={res_no['seq_len']} | acc={res_no['eval_acc']:.4f} | loss={res_no['eval_loss']:.4f} | time={res_no['train_sec']:.2f}s")
    print(f"[MQAR Symplectic] T={res_yes['seq_len']} | acc={res_yes['eval_acc']:.4f} | loss={res_yes['eval_loss']:.4f} | time={res_yes['train_sec']:.2f}s")
    Path("benchmark_results/clutch_mqar_benchmark.json").write_text(
        json.dumps({"no_clutch": res_no, "symplectic_clutch": res_yes}, indent=2)
    )


if __name__ == "__main__":
    main()
