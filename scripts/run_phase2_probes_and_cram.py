#!/usr/bin/env python3
"""
Phase-2 Controlled Probe Hypotheses (H1a, H2, H3/WY, H4, H6) & CRAM Equilibrium Benchmark.
Saves 3-seed mean +/- std results to `benchmark_results/phase2_probes_and_cram.json`.
"""

from __future__ import annotations

import json
import math
import statistics
import sys
from pathlib import Path

import torch
import torch.nn.functional as F

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts" / "training"))

from benchmarks.probes.models import ProbeNet
from benchmarks.probes.tasks import (
    DIR_CHAIN_VOCAB,
    DIR_NODES,
    MQAR_PAIR_VOCAB,
    VALS,
    directional_chain_batch,
    overwrite_mqar_pair_batch,
    track_batch,
)


def _mean_std(vals: list[float]) -> dict:
    return {
        "mean": round(statistics.mean(vals), 4),
        "std": round(statistics.pstdev(vals), 4),
        "seeds": [round(v, 4) for v in vals],
    }


def run_h1a_directional(device: torch.device, seeds=(0, 1, 2), steps=1500, batch=64):
    out = {}
    for kind in ("savg_dir_sym", "savg_dir_dual"):
        accs, fwd_accs, rev_accs = [], [], []
        for s in seeds:
            torch.manual_seed(s)
            g = torch.Generator().manual_seed(100 + s)
            net = ProbeNet(kind, vocab=DIR_CHAIN_VOCAB, n_classes=DIR_NODES, d_model=64, preset="m512").to(device)
            opt = torch.optim.AdamW(net.parameters(), lr=2e-3)
            for _ in range(steps):
                x, y, _ = directional_chain_batch(batch, n_edges=6, gen=g)
                loss = F.cross_entropy(net(x.to(device)), y.to(device))
                opt.zero_grad()
                loss.backward()
                opt.step()
            net.eval()
            eg = torch.Generator().manual_seed(900 + s)
            correct, fwd_c, fwd_n, rev_c, rev_n, total = 0, 0, 0, 0, 0, 0
            with torch.no_grad():
                for _ in range(16):
                    x, y, is_rev = directional_chain_batch(64, n_edges=6, gen=eg)
                    pred = net(x.to(device)).argmax(dim=-1).cpu()
                    hit = pred == y
                    correct += int(hit.sum().item())
                    total += y.numel()
                    fwd_m = ~is_rev
                    rev_m = is_rev
                    fwd_c += int(hit[fwd_m].sum().item())
                    fwd_n += int(fwd_m.sum().item())
                    rev_c += int(hit[rev_m].sum().item())
                    rev_n += int(rev_m.sum().item())
            accs.append(correct / total)
            fwd_accs.append(fwd_c / max(1, fwd_n))
            rev_accs.append(rev_c / max(1, rev_n))
        out[kind] = {
            "state_floats": net.state_floats,
            "params": net.n_params,
            "overall_acc": _mean_std(accs),
            "fwd_acc": _mean_std(fwd_accs),
            "rev_acc": _mean_std(rev_accs),
        }
        print(f"[H1a] {kind:15s} (state={net.state_floats}): overall={out[kind]['overall_acc']['mean']:.4f} "
              f"(fwd={out[kind]['fwd_acc']['mean']:.4f}, rev={out[kind]['rev_acc']['mean']:.4f})")
    return out


def run_h2_wy_cram_mqar(device: torch.device, seeds=(0, 1, 2), steps=1500, batch=64):
    out = {}
    for kind in ("mh_pt_erase", "mh_pt_erase_gdn2", "mh_pt_erase_wy", "mh_pt_erase_cram"):
        accs, ow_accs, sg_accs, cram_steps = [], [], [], []
        for s in seeds:
            torch.manual_seed(s)
            g = torch.Generator().manual_seed(200 + s)
            net = ProbeNet(kind, vocab=MQAR_PAIR_VOCAB, n_classes=VALS, d_model=64, preset="m512").to(device)
            opt = torch.optim.AdamW(net.parameters(), lr=2e-3)
            for _ in range(steps):
                x, y, _ = overwrite_mqar_pair_batch(batch, n_writes=12, n_distinct_keys=6, gen=g)
                loss = F.cross_entropy(net(x.to(device)), y.to(device))
                opt.zero_grad()
                loss.backward()
                opt.step()
            net.eval()
            eg = torch.Generator().manual_seed(950 + s)
            c_all, c_ow, n_ow, c_sg, n_sg, tot = 0, 0, 0, 0, 0, 0
            st_taken = []
            with torch.no_grad():
                for _ in range(16):
                    x, y, ow = overwrite_mqar_pair_batch(64, n_writes=12, n_distinct_keys=6, gen=eg)
                    pred = net(x.to(device)).argmax(dim=-1).cpu()
                    if getattr(net.layers[0], "cram", None) is not None:
                        st_taken.append(net.layers[0].cram.last_steps_taken)
                    hit = pred == y
                    c_all += int(hit.sum().item())
                    tot += y.numel()
                    c_ow += int(hit[ow].sum().item())
                    n_ow += int(ow.sum().item())
                    c_sg += int(hit[~ow].sum().item())
                    n_sg += int((~ow).sum().item())
            accs.append(c_all / tot)
            ow_accs.append(c_ow / max(1, n_ow))
            sg_accs.append(c_sg / max(1, n_sg))
            if st_taken:
                cram_steps.append(sum(st_taken) / len(st_taken))
        entry = {
            "state_floats": net.state_floats,
            "params": net.n_params,
            "overall_acc": _mean_std(accs),
            "overwritten_acc": _mean_std(ow_accs),
            "single_write_acc": _mean_std(sg_accs),
        }
        if cram_steps:
            entry["cram_mean_equil_steps"] = _mean_std(cram_steps)
        out[kind] = entry
        print(f"[H2/WY/CRAM] {kind:18s}: overall={entry['overall_acc']['mean']:.4f} "
              f"(ow={entry['overwritten_acc']['mean']:.4f}, single={entry['single_write_acc']['mean']:.4f})")
    return out


def run_h4_s5_tracking(device: torch.device, seeds=(0, 1, 2), steps=1800, batch=64):
    out = {}
    for kind in ("lie", "mh_pt_erase", "lie_id"):
        acc16, acc32 = [], []
        for s in seeds:
            torch.manual_seed(s)
            g = torch.Generator().manual_seed(300 + s)
            net = ProbeNet(kind, vocab=4, n_classes=120, d_model=64, preset="m512").to(device)
            opt = torch.optim.AdamW(net.parameters(), lr=2e-3)
            for _ in range(steps):
                x, y = track_batch("s5", batch, 16, gen=g)
                logits = net(x.to(device), all_positions=True)
                loss = F.cross_entropy(logits.reshape(-1, 120), y.to(device).reshape(-1))
                opt.zero_grad()
                loss.backward()
                torch.nn.utils.clip_grad_norm_(net.parameters(), 1.0)
                opt.step()
            net.eval()
            eg = torch.Generator().manual_seed(980 + s)
            with torch.no_grad():
                x16, y16 = track_batch("s5", 512, 16, gen=eg)
                p16 = net(x16.to(device), all_positions=True)[:, -1].argmax(dim=-1).cpu()
                acc16.append(float((p16 == y16[:, -1]).float().mean().item()))

                x32, y32 = track_batch("s5", 512, 32, gen=eg)
                p32 = net(x32.to(device), all_positions=True)[:, -1].argmax(dim=-1).cpu()
                acc32.append(float((p32 == y32[:, -1]).float().mean().item()))
        out[kind] = {
            "state_floats": net.state_floats,
            "params": net.n_params,
            "s5_len16_final_acc": _mean_std(acc16),
            "s5_len32_extrap_final_acc": _mean_std(acc32),
        }
        print(f"[H4 S5] {kind:14s}: len16={out[kind]['s5_len16_final_acc']['mean']:.4f}, "
              f"len32_extrap={out[kind]['s5_len32_extrap_final_acc']['mean']:.4f} (chance=0.0083)")
    return out


def run_h6_state_quantization(device: torch.device):
    from imf.mor_weft_bridge import load_mor_from_imf
    from train_imf_corpus import load_dataset, get_batch

    imf_path = ROOT / "checkpoints" / "mor_codebpe4096_512d_16h_4l_3k.imf"
    model, _ = load_mor_from_imf(imf_path, device=device)
    model.eval()
    tok, _, val_data = load_dataset(use_bpe=True, target_vocab_size=4096, bpe_train_chars=1_000_000, bpe_type="code")

    torch.manual_seed(2026)
    B, T = 8, 128
    vx, vy = get_batch(val_data, batch_size=B, seq_len=T, device=device)

    out = {}
    ref_logits = None
    with torch.no_grad():
        for mode in ("none", "fp8", "int8", "int4"):
            st = model.init_streaming_states(B, device)
            step_logits = []
            for t in range(T):
                lg, st = model.generate_step(vx[:, t], st, state_quant=mode)
                step_logits.append(lg)
            logits_all = torch.stack(step_logits, dim=1)  # [B, T, V]
            ce = float(F.cross_entropy(logits_all.reshape(-1, tok.vocab_size), vy.reshape(-1)).item())
            ppl = math.exp(min(ce, 20.0))
            if mode == "none":
                ref_logits = logits_all
                cos = 1.0
                top1_agree = 1.0
            else:
                cos = float(
                    F.cosine_similarity(
                        ref_logits.reshape(-1, tok.vocab_size).float(),
                        logits_all.reshape(-1, tok.vocab_size).float(),
                        dim=-1,
                    ).mean().item()
                )
                top1_agree = float((ref_logits.argmax(dim=-1) == logits_all.argmax(dim=-1)).float().mean().item())
            out[mode] = {
                "val_loss_128": round(ce, 4),
                "val_ppl_128": round(ppl, 2),
                "logit_cosine_vs_fp32": round(cos, 6),
                "top1_agreement_vs_fp32": round(top1_agree, 4),
            }
            print(f"[H6 StateQuant] {mode:5s}: PPL={ppl:.2f} | cos={cos:.6f} | top1_agree={top1_agree:.4f}")
    return out


def run_cram_equilibrium_benchmark(device: torch.device, seeds=(0, 1, 2)):
    """
    Item 5: CRAM Energy-Minimization Equilibrium Head vs Fixed Unrolled Residual Steps
    on High-Noise Associative Prototype Recall (64 prototypes in R^64, SNR = -3 dB).
    """
    import time
    from imf.holographic_entanglement_pipeline import CRAMEquilibriumHead

    out = {}
    for mode in ("no_refinement", "unrolled_mlp_4step", "cram_equilibrium_adaptive"):
        accs, steps_used, ms_list = [], [], []
        for s in seeds:
            torch.manual_seed(400 + s)
            prototypes = F.normalize(torch.randn(64, 64, device=device), dim=-1) * 2.5
            clf = torch.nn.Linear(64, 64, bias=False).to(device)
            if mode == "no_refinement":
                head = torch.nn.Identity().to(device)
            elif mode == "unrolled_mlp_4step":
                blk = torch.nn.Sequential(torch.nn.RMSNorm(64), torch.nn.Linear(64, 64, bias=False), torch.nn.SiLU(), torch.nn.Linear(64, 64, bias=False)).to(device)

                class Unrolled4(torch.nn.Module):
                    def __init__(self, b):
                        super().__init__()
                        self.b = b
                    def forward(self, z):
                        for _ in range(4):
                            z = z + 0.25 * self.b(z)
                        return z

                head = Unrolled4(blk)
            else:
                head = CRAMEquilibriumHead(d_model=64, num_attractors=64, beta=2.5, step_size=0.45, max_steps=12, eps=5e-3, phantom_grad=True).to(device)

            opt = torch.optim.AdamW(list(head.parameters()) + list(clf.parameters()), lr=3e-3)
            torch.cuda.synchronize() if device.type == "cuda" else None
            t0 = time.perf_counter()
            for _ in range(600):
                y = torch.randint(0, 64, (128,), device=device)
                x_noisy = prototypes[y] + 1.35 * torch.randn(128, 64, device=device)
                z_out = head(x_noisy)
                loss = F.cross_entropy(clf(z_out), y)
                opt.zero_grad()
                loss.backward()
                opt.step()
            torch.cuda.synchronize() if device.type == "cuda" else None
            ms_list.append((time.perf_counter() - t0) * 1000.0 / 600.0)

            head.eval(); clf.eval()
            with torch.no_grad():
                yt = torch.randint(0, 64, (2048,), device=device)
                xt = prototypes[yt] + 1.35 * torch.randn(2048, 64, device=device)
                zt = head(xt)
                accs.append(float((clf(zt).argmax(dim=-1) == yt).float().mean().item()))
                steps_used.append(float(getattr(head, "last_steps_taken", 4 if "4step" in mode else 0)))
        out[mode] = {
            "recall_acc": _mean_std(accs),
            "mean_steps": round(sum(steps_used) / len(steps_used), 2),
            "ms_per_train_step": round(sum(ms_list) / len(ms_list), 3),
        }
        print(f"[Item5 CRAM] {mode:26s}: acc={out[mode]['recall_acc']['mean']:.4f} | "
              f"steps={out[mode]['mean_steps']} | {out[mode]['ms_per_train_step']:.3f} ms/step")
    return out


def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", type=str, default="", help="Comma-separated subset: h1a,h2,h4,h6,cram")
    ap.add_argument("--h4_steps", type=int, default=1200)
    args = ap.parse_args()
    only = {s.strip() for s in args.only.split(",") if s.strip()}

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    out_p = ROOT / "benchmark_results" / "phase2_probes_and_cram.json"
    results = json.loads(out_p.read_text()) if out_p.exists() else {}

    if not only or "h1a" in only:
        results["H1a_directional_reversal_recall"] = run_h1a_directional(device)
        out_p.write_text(json.dumps(results, indent=2))
    if not only or "h2" in only:
        results["H2_WY_CRAM_hard_overwrite_mqar"] = run_h2_wy_cram_mqar(device)
        out_p.write_text(json.dumps(results, indent=2))
    if not only or "h4" in only:
        results["H4_non_abelian_s5_tracking"] = run_h4_s5_tracking(device, steps=args.h4_steps)
        out_p.write_text(json.dumps(results, indent=2))
    if not only or "h6" in only:
        results["H6_recurrent_state_quantization_512d"] = run_h6_state_quantization(device)
        out_p.write_text(json.dumps(results, indent=2))
    if not only or "cram" in only:
        results["Item5_CRAM_equilibrium_vs_unrolled"] = run_cram_equilibrium_benchmark(device)
        out_p.write_text(json.dumps(results, indent=2))
    print(f"[+] Saved Phase-2 & CRAM results to {out_p}")


if __name__ == "__main__":
    main()
