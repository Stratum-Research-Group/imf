"""
Unified Benchmark Suite for Holographic LLM Research Frontiers (Directions 1-5):
  1. O(log L) ParallelComplexHRRState vs. Triton sequential HolographicHRRState
  2. CausalHolographicMERABulk latency
  3. HybridHolographicLiteralLayer vs. pure HRR on distractor-overloaded recall
  4. Phase-preserving Complex E8 quantization vs. naive real E8
  5. Noisy/Occluded Modality Benchmark (ASR dropout, OCR substitution, burst packet loss)

Saves results to benchmark_results/holographic_research_frontiers.json.
"""

import json
import math
import os
import time

import torch
import torch.nn as nn
import torch.nn.functional as F

from imf.cayley_sequence_layer import IMFCayleySequenceLayer
from imf.holographic_complex_e8_plq import ComplexE8Quantizer
from imf.holographic_hrr_layer import HolographicHRRState, hrr_bind, hrr_unbind
from imf.holographic_hybrid_router import HybridHolographicLiteralLayer
from imf.holographic_mera_bulk import CausalHolographicMERABulk
from imf.holographic_parallel_scan import ParallelComplexHRRState
from imf.models.holographic_lm import HolographicLM


def _bench(fn, device: str, warmup: int = 3, iters: int = 10) -> float:
    for _ in range(warmup):
        _ = fn()
    if device == "cuda":
        torch.cuda.synchronize()
    t0 = time.perf_counter()
    for _ in range(iters):
        _ = fn()
    if device == "cuda":
        torch.cuda.synchronize()
    return round(((time.perf_counter() - t0) / iters) * 1000.0, 3)


def bench_dir1_and_dir2(device: str) -> list[dict]:
    bsz, dim = 4, 256
    par_hrr = ParallelComplexHRRState(dim=dim).to(device).eval()
    seq_hrr = HolographicHRRState(dim=dim).to(device).eval()
    c_mera = CausalHolographicMERABulk(dim=dim, num_scales=3).to(device).eval()

    rows = []
    with torch.no_grad():
        for seq_len in (128, 512, 1024, 2048):
            x = torch.randn(bsz, seq_len, dim, device=device)
            rows.append(
                {
                    "seq_len": seq_len,
                    "parallel_complex_hrr_ms": _bench(lambda: par_hrr(x), device),
                    "triton_seq_hrr_ms": _bench(lambda: seq_hrr(x), device),
                    "causal_mera_ms": _bench(lambda: c_mera(x), device),
                }
            )
    return rows


def bench_dir3_distractor_recall(device: str) -> dict:
    torch.manual_seed(42)
    vocab_size, dim = 32, 96
    half = vocab_size // 2

    def make_batch(bsz: int):
        keys = torch.stack([torch.randperm(half, device=device)[:3] for _ in range(bsz)])
        vals = torch.randint(half, vocab_size, (bsz, 3), device=device)
        prompt = torch.empty(bsz, 7, dtype=torch.long, device=device)
        prompt[:, 0:6:2] = keys
        prompt[:, 1:6:2] = vals
        pick = torch.randint(0, 3, (bsz,), device=device)
        b_idx = torch.arange(bsz, device=device)
        prompt[:, -1] = keys[b_idx, pick]
        distractors = torch.randint(0, vocab_size, (bsz, 12), device=device)
        return torch.cat([distractors, prompt], dim=1), vals[b_idx, pick]

    class TinyRecallNet(nn.Module):
        def __init__(self, core: nn.Module):
            super().__init__()
            self.emb = nn.Embedding(vocab_size, dim)
            self.core = core
            self.head = nn.Linear(dim, vocab_size, bias=False)

        def forward(self, ids: torch.Tensor) -> torch.Tensor:
            return self.head(self.core(self.emb(ids)))[:, -1, :]

    out = {}
    for name, core in (
        ("pure_parallel_hrr", ParallelComplexHRRState(dim=dim)),
        ("hybrid_hrr_literal_k8", HybridHolographicLiteralLayer(dim=dim, top_k=8)),
    ):
        torch.manual_seed(42)
        net = TinyRecallNet(core).to(device)
        opt = torch.optim.AdamW(net.parameters(), lr=5e-3)
        net.train()
        for _ in range(150):
            x, y = make_batch(32)
            loss = F.cross_entropy(net(x), y)
            opt.zero_grad()
            loss.backward()
            opt.step()

        net.eval()
        with torch.no_grad():
            x_eval, y_eval = make_batch(128)
            acc = (net(x_eval).argmax(dim=-1) == y_eval).float().mean().item()
        out[name] = round(acc, 4)
    return out


def bench_dir4_complex_e8(device: str) -> dict:
    torch.manual_seed(19)
    z = torch.complex(torch.randn(128, 8, device=device), torch.randn(128, 8, device=device))

    rows = []
    for phase_bits in (2, 3, 4):
        q = ComplexE8Quantizer(phase_bits=phase_bits).to(device)
        q_naive = q.quantize_naive_complex(z)
        q_polar = q.quantize_phase_preserving(z)
        err_naive = torch.angle(z * torch.conj(q_naive)).abs().mean().item()
        err_polar = torch.angle(z * torch.conj(q_polar)).abs().mean().item()
        rows.append(
            {
                "phase_bits": phase_bits,
                "naive_real_e8_phase_err_rad": round(err_naive, 4),
                "polar_complex_e8_phase_err_rad": round(err_polar, 4),
            }
        )
    return {"e8_phase_quantization": rows}


def bench_dir5_noisy_modalities(device: str) -> list[dict]:
    with open("data/real_text_sample.txt", "rb") as f:
        data = torch.tensor(list(f.read()), dtype=torch.long)
    split = int(len(data) * 0.9)
    train_data, val_data = data[:split], data[split:]
    seq_len, batch_size = 64, 16

    def get_batch(src):
        idx = torch.randint(0, len(src) - seq_len - 1, (batch_size,))
        x = torch.stack([src[i : i + seq_len] for i in idx]).to(device)
        y = torch.stack([src[i + 1 : i + 1 + seq_len] for i in idx]).to(device)
        return x, y

    class CayleyLM(nn.Module):
        def __init__(self):
            super().__init__()
            self.emb = nn.Embedding(256, 192)
            self.l1 = IMFCayleySequenceLayer(192)
            self.l2 = IMFCayleySequenceLayer(192)
            self.norm = nn.LayerNorm(192)
            self.head = nn.Linear(192, 256, bias=False)
            self.head.weight = self.emb.weight

        def forward(self, x, prompt_mask=None):
            h = self.emb(x)
            if prompt_mask is not None:
                h = h * prompt_mask.unsqueeze(-1)
            return self.head(self.norm(self.l2(self.l1(h))))

    results = []
    for name, model in (
        ("IMFCayleyLM", CayleyLM().to(device)),
        ("HolographicLM", HolographicLM(vocab_size=256, dim=192, num_layers=2, num_scales=2).to(device)),
    ):
        torch.manual_seed(42)
        opt = torch.optim.AdamW(model.parameters(), lr=3e-3)
        model.train()
        for _ in range(120):
            x, y = get_batch(train_data)
            loss = F.cross_entropy(model(x).reshape(-1, 256), y.reshape(-1))
            opt.zero_grad()
            loss.backward()
            opt.step()

        model.eval()
        with torch.no_grad():
            def eval_mode(mode: str) -> float:
                torch.manual_seed(999)
                losses = []
                for _ in range(16):
                    x, y = get_batch(val_data)
                    mask = None
                    if mode == "asr_30pct_dropout":
                        mask = (torch.rand_like(x.float()) > 0.30).float()
                        mask[:, -16:] = 1.0  # keep target prediction window intact
                    elif mode == "ocr_20pct_substitution":
                        corrupt = torch.rand_like(x[:, :-16].float()) < 0.20
                        rand_tok = torch.randint_like(x[:, :-16], 0, 256)
                        x = torch.cat([torch.where(corrupt, rand_tok, x[:, :-16]), x[:, -16:]], dim=1)
                    elif mode == "packet_25pct_burst_loss":
                        mask = torch.ones_like(x, dtype=torch.float32)
                        mask[:, 16:32] = 0.0
                    logits = model(x, prompt_mask=mask)
                    losses.append(F.cross_entropy(logits[:, -16:, :].reshape(-1, 256), y[:, -16:].reshape(-1)).item())
                return round(math.exp(min(sum(losses) / len(losses), 20.0)), 2)

            results.append(
                {
                    "model": name,
                    "clean_ppl": eval_mode("clean"),
                    "asr_30pct_dropout_ppl": eval_mode("asr_30pct_dropout"),
                    "ocr_20pct_substitution_ppl": eval_mode("ocr_20pct_substitution"),
                    "packet_25pct_burst_loss_ppl": eval_mode("packet_25pct_burst_loss"),
                }
            )
    return results


def main() -> None:
    device = "cuda" if torch.cuda.is_available() else "cpu"
    report = {
        "dir1_2_parallel_and_causal_mera_ms": bench_dir1_and_dir2(device),
        "dir3_distractor_recall_acc": bench_dir3_distractor_recall(device),
        "dir4_complex_e8_phase_error": bench_dir4_complex_e8(device),
        "dir5_noisy_modalities_ppl": bench_dir5_noisy_modalities(device),
    }

    os.makedirs("benchmark_results", exist_ok=True)
    out_path = "benchmark_results/holographic_research_frontiers.json"
    with open(out_path, "w") as f:
        json.dump(report, f, indent=2)
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
