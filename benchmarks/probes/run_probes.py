"""Run S5 / cyclic / overwrite-MQAR probes over memory layers, several seeds, CPU.

Usage: python -m benchmarks.probes.run_probes [--steps 1500] [--seeds 3] [--kinds none,gdn,savg,lie,hrr]
Writes benchmark_results/probe_results.json. Final-answer supervision only; chance levels are reported.
"""
import argparse
import json
import statistics
import time
from pathlib import Path

import torch
import torch.nn.functional as F

from benchmarks.probes import tasks
from benchmarks.probes.models import ProbeNet

S5_TRAIN_LEN, S5_EVAL_LENS = 6, (6, 12, 24)
VAR_LO, VAR_HI, VAR_EVAL = 2, 16, (8, 12, 16, 24)  # 24 is extrapolation; others are fresh in-range sequences


DEV = torch.device("cuda" if torch.cuda.is_available() else "cpu")


def _acc(net, x, y):
    with torch.no_grad():
        return (net(x.to(DEV)).argmax(-1) == y.to(DEV)).float().mean().item()


def run_group_task(kind, name, seed, steps, bs, preset="round1"):
    torch.manual_seed(seed)
    gen = torch.Generator().manual_seed(seed + 1000)
    batch = tasks.s5_batch if name == "s5" else tasks.cyclic_batch
    ncls = len(tasks.S5_PERMS) if name == "s5" else tasks.CYC_N
    net = ProbeNet(kind, vocab=4, n_classes=ncls, preset=preset).to(DEV)
    opt = torch.optim.AdamW(net.parameters(), lr=2e-3, weight_decay=0.01)
    for _ in range(steps):
        x, y = (t.to(DEV) for t in batch(bs, S5_TRAIN_LEN, gen))
        loss = F.cross_entropy(net(x), y)
        opt.zero_grad(); loss.backward(); torch.nn.utils.clip_grad_norm_(net.parameters(), 1.0); opt.step()
    ev = torch.Generator().manual_seed(seed + 2000)
    out = {"train_acc": _acc(net, *batch(1024, S5_TRAIN_LEN, ev))}
    for L in S5_EVAL_LENS:
        out[f"len{L}"] = _acc(net, *batch(1024, L, ev))
    out["chance"] = 1.0 / ncls
    return out, net


def run_var_task(kind, name, seed, steps, bs, preset="round1"):
    """name in {'s5v','cycv'}: train on mixed lengths 2..8 (identity-padded), test in-dist and beyond."""
    base = "s5" if name == "s5v" else "cyc"
    ncls = len(tasks.S5_PERMS) if base == "s5" else tasks.CYC_N
    fixed = tasks.s5_batch if base == "s5" else tasks.cyclic_batch
    torch.manual_seed(seed)
    gen = torch.Generator().manual_seed(seed + 1000)
    net = ProbeNet(kind, vocab=4, n_classes=ncls, preset=preset).to(DEV)
    opt = torch.optim.AdamW(net.parameters(), lr=2e-3, weight_decay=0.01)
    for _ in range(steps):
        x, y = (t.to(DEV) for t in tasks.var_len_batch(base, bs, VAR_LO, VAR_HI, gen))
        loss = F.cross_entropy(net(x), y)
        opt.zero_grad(); loss.backward(); torch.nn.utils.clip_grad_norm_(net.parameters(), 1.0); opt.step()
    ev = torch.Generator().manual_seed(seed + 2000)
    out = {"in_dist": _acc(net, *tasks.var_len_batch(base, 1024, VAR_LO, VAR_HI, ev))}
    for L in VAR_EVAL:
        out[f"len{L}"] = _acc(net, *fixed(1024, L, ev))
    out["chance"] = 1.0 / ncls
    return out, net


TRACK_TRAIN, TRACK_EVAL = 16, (16, 32, 64)


def run_track_task(kind, name, seed, steps, bs, preset="round1"):
    """name in {'s5t','cyct'}: per-position running-state supervision at length 16; test at 16 (fresh), 32, 64."""
    base = "s5" if name == "s5t" else "cyc"
    ncls = len(tasks.S5_PERMS) if base == "s5" else tasks.CYC_N
    torch.manual_seed(seed)
    gen = torch.Generator().manual_seed(seed + 1000)
    net = ProbeNet(kind, vocab=4, n_classes=ncls, preset=preset).to(DEV)
    opt = torch.optim.AdamW(net.parameters(), lr=2e-3, weight_decay=0.01)
    for _ in range(steps):
        x, y = (t.to(DEV) for t in tasks.track_batch(base, bs, TRACK_TRAIN, gen))
        loss = F.cross_entropy(net(x, all_positions=True).reshape(-1, ncls), y.reshape(-1))
        opt.zero_grad(); loss.backward(); torch.nn.utils.clip_grad_norm_(net.parameters(), 1.0); opt.step()
    ev = torch.Generator().manual_seed(seed + 2000)
    out = {}
    for L in TRACK_EVAL:
        x, y = (t.to(DEV) for t in tasks.track_batch(base, 512, L, ev))
        with torch.no_grad():
            pred = net(x, all_positions=True).argmax(-1)
        out[f"len{L}_all"] = (pred == y).float().mean().item()
        out[f"len{L}_last"] = (pred[:, -1] == y[:, -1]).float().mean().item()
    out["chance"] = 1.0 / ncls
    return out, net


NEEDLE_TRAIN, NEEDLE_EVAL = (4, 64), (8, 32, 64, 128)   # 128 is beyond the training distance


def run_needle_task(kind, seed, steps, bs, preset="round1"):
    torch.manual_seed(seed)
    gen = torch.Generator().manual_seed(seed + 1000)
    net = ProbeNet(kind, vocab=tasks.NEEDLE_VOCAB, n_classes=tasks.VALS, preset=preset).to(DEV)
    opt = torch.optim.AdamW(net.parameters(), lr=2e-3, weight_decay=0.01)
    lo, hi = NEEDLE_TRAIN
    width = hi + 2
    for step in range(steps):
        # curriculum: max distance grows from 8 to `hi` over the first 70% of training (left-padded to a fixed width)
        cur_hi = int(8 + (hi - 8) * min(1.0, step / (0.7 * steps)))
        x, y, _ = (t.to(DEV) for t in tasks.needle_batch(bs, 2, max(cur_hi, 2), gen, width=width))
        loss = F.cross_entropy(net(x), y)
        opt.zero_grad(); loss.backward(); torch.nn.utils.clip_grad_norm_(net.parameters(), 1.0); opt.step()
    ev = torch.Generator().manual_seed(seed + 2000)
    out = {}
    for D in NEEDLE_EVAL:
        x, y, _ = (t.to(DEV) for t in tasks.needle_batch(512, D, D, ev, width=D + 2))
        with torch.no_grad():
            out[f"dist{D}"] = (net(x).argmax(-1) == y).float().mean().item()
    out["chance"] = 1.0 / tasks.VALS
    return out, net


def run_mqar(kind, seed, steps, bs, preset="round1", writes=12, keys=6, pair=False):
    batcher = tasks.overwrite_mqar_pair_batch if pair else tasks.overwrite_mqar_batch
    vocab = tasks.MQAR_PAIR_VOCAB if pair else tasks.MQAR_VOCAB
    torch.manual_seed(seed)
    gen = torch.Generator().manual_seed(seed + 1000)
    net = ProbeNet(kind, vocab=vocab, n_classes=tasks.VALS, preset=preset).to(DEV)
    opt = torch.optim.AdamW(net.parameters(), lr=2e-3, weight_decay=0.01)
    for _ in range(steps):
        x, y, _ = (t.to(DEV) for t in batcher(bs, n_writes=writes, n_distinct_keys=keys, gen=gen))
        loss = F.cross_entropy(net(x), y)
        opt.zero_grad(); loss.backward(); torch.nn.utils.clip_grad_norm_(net.parameters(), 1.0); opt.step()
    ev = torch.Generator().manual_seed(seed + 2000)
    x, y, ow = (t.to(DEV) for t in batcher(4096, n_writes=writes, n_distinct_keys=keys, gen=ev))
    with torch.no_grad():
        ok = (net(x).argmax(-1) == y)
    return {"acc_all": ok.float().mean().item(), "acc_overwritten": ok[ow].float().mean().item(),
            "acc_single_write": ok[~ow].float().mean().item(), "frac_overwritten": ow.float().mean().item(),
            "chance": 1.0 / tasks.VALS}, net


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--steps", type=int, default=1500)
    ap.add_argument("--seeds", type=int, default=3)
    ap.add_argument("--bs", type=int, default=64)
    ap.add_argument("--kinds", default="none,gdn,savg,lie,hrr")
    ap.add_argument("--tasks", default="cyclic,s5,mqar")
    ap.add_argument("--var-hi", type=int, default=16)
    ap.add_argument("--needle-train-hi", type=int, default=64)
    ap.add_argument("--needle-eval", default="8,32,64,128")
    ap.add_argument("--preset", default="round1", choices=["round1", "m512"])
    ap.add_argument("--mqar-writes", type=int, default=12)
    ap.add_argument("--mqar-keys", type=int, default=6)
    ap.add_argument("--out", default="benchmark_results/probe_results.json")
    a = ap.parse_args()
    torch.set_num_threads(2)
    global VAR_HI, NEEDLE_TRAIN, NEEDLE_EVAL
    VAR_HI = a.var_hi
    NEEDLE_TRAIN = (4, a.needle_train_hi)
    NEEDLE_EVAL = tuple(int(v) for v in a.needle_eval.split(','))
    print(f"device={DEV}", flush=True)
    res = {"config": vars(a), "torch": torch.__version__, "results": {}}
    for kind in a.kinds.split(","):
        for task in a.tasks.split(","):
            runs, t0 = [], time.time()
            for s in range(a.seeds):
                if task == "needle":
                    r, net = run_needle_task(kind, s, a.steps, a.bs, a.preset)
                elif task in ("mqar", "mqar_pair"):
                    r, net = run_mqar(kind, s, a.steps, a.bs, a.preset, a.mqar_writes, a.mqar_keys, pair=(task == "mqar_pair"))
                elif task in ("s5t", "cyct"):
                    r, net = run_track_task(kind, task, s, a.steps, a.bs, a.preset)
                elif task in ("s5v", "cycv"):
                    r, net = run_var_task(kind, task, s, a.steps, a.bs, a.preset)
                else:
                    r, net = run_group_task(kind, task, s, a.steps, a.bs, a.preset)
                sf = net.state_floats
                runs.append(r)
            agg = {k: {"mean": statistics.fmean(r[k] for r in runs),
                       "sd": statistics.stdev(r[k] for r in runs) if len(runs) > 1 else 0.0} for k in runs[0]}
            res["results"][f"{kind}/{task}"] = {"state_floats": sf, "n_params": net.n_params, "agg": agg, "per_seed": runs, "sec": time.time() - t0}
            print(f"{kind:5s} {task:6s} state={sf:5d} params={net.n_params:7d} " + " ".join(f"{k}={v['mean']:.3f}±{v['sd']:.3f}" for k, v in agg.items() if k != "chance"), flush=True)
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(json.dumps(res, indent=2))


if __name__ == "__main__":
    main()
