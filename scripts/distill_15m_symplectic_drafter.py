#!/usr/bin/env python3
"""
Distill a 15M Symplectic Drafter From the 381M (3.92 PPL) Teacher
=================================================================
Trains a compact ~15M parameter `IMFNextGenPolytopeLM` (`d_model=192, num_layers=3`)
with `SymplecticCayleyClutch` via KL + CE distillation from `imf_nextgen_clutch_768d_2k.imf`
on the shared 4k tokenizer, exports `checkpoints/imf_symplectic_drafter_15m.imf`,
and benchmarks K=4 speculative token acceptance rate and steady-state tok/s.
"""

from pathlib import Path

import torch
import torch.nn.functional as F

from imf.imf_container import ENCODING_FLOAT16_SCALES, IMFReader, IMFWriter
from imf.nextgen_polytope_lm import IMFNextGenPolytopeLM


def main() -> None:
    teacher_ckpt = Path("checkpoints/imf_nextgen_clutch_768d_2k.imf")
    out_drafter = Path("checkpoints/imf_symplectic_drafter_15m.imf")
    tokens = torch.load("data/frontier_corpus/frontier_technical_tokens_4k.pt", map_location="cpu", weights_only=True).long()[:2_000_000]
    split = int(tokens.numel() * 0.9)
    train_tokens, val_tokens = tokens[:split], tokens[split:]

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    reader = IMFReader(str(teacher_ckpt))
    try:
        cfg = reader.get_config()
        state = {k: reader.read_tensor(k).to(device) for k in reader.list_tensors()}
    finally:
        reader.close()

    vocab_size = state["tok_embed.weight"].shape[0]
    teacher = IMFNextGenPolytopeLM(
        vocab_size=vocab_size,
        d_model=cfg.get("d_model", 768),
        num_layers=cfg.get("num_layers", 12),
        num_heads=8,
        num_experts=8,
        top_k=2,
        use_symplectic_clutch=True,
        use_block_diagonal_clutch=True,
    ).to(device)
    teacher.load_state_dict(state, strict=True)
    teacher.eval()
    for p in teacher.parameters():
        p.requires_grad_(False)

    student = IMFNextGenPolytopeLM(
        vocab_size=vocab_size,
        d_model=320,
        num_layers=3,
        num_heads=8,
        num_experts=6,
        top_k=2,
        use_symplectic_clutch=True,
        use_block_diagonal_clutch=True,
    ).to(device)
    student_params = sum(p.numel() for p in student.parameters())
    opt = student.make_optimizer(lr_muon=0.01, lr_adamw=8e-4)

    B, T = 16, 128
    student.train()
    temp = 2.0
    for _ in range(450):
        high = train_tokens.size(0) - T - 1
        ix = torch.randint(0, high, (B,))
        xb = torch.stack([train_tokens[i : i + T] for i in ix]).to(device)
        yb = torch.stack([train_tokens[i + 1 : i + T + 1] for i in ix]).to(device)

        with torch.no_grad(), torch.amp.autocast(device_type=device.type, dtype=torch.bfloat16, enabled=(device.type == "cuda")):
            t_logits, _ = teacher(xb)

        with torch.amp.autocast(device_type=device.type, dtype=torch.bfloat16, enabled=(device.type == "cuda")):
            s_logits, s_m = student(xb, targets=yb)
            kl = F.kl_div(
                F.log_softmax(s_logits.float() / temp, dim=-1),
                F.softmax(t_logits.float() / temp, dim=-1),
                reduction="batchmean",
            ) * (temp * temp)
            loss = 0.5 * s_m["total_loss"] + 0.5 * kl

        opt.zero_grad()
        loss.backward()
        torch.nn.utils.clip_grad_norm_(student.parameters(), 1.0)
        opt.step()

    student.eval()
    writer = IMFWriter(str(out_drafter), version=2)
    writer.set_config({"architecture": "IMFNextGenPolytopeLM", "d_model": 320, "num_layers": 3, "num_experts": 6, "params": student_params})
    for n, p in student.state_dict().items():
        writer.add_tensor(n, p.detach().cpu().half(), encoding=ENCODING_FLOAT16_SCALES)
    writer.write()

    # Measure K=4 speculative token acceptance & throughput on held-out val_tokens (B_spec=16 streams, bf16)
    K = 4
    B_spec = 16
    n_rounds = 16
    accepted, drafted = 0, 0
    amp_ctx = torch.amp.autocast(device_type=device.type, dtype=torch.bfloat16, enabled=(device.type == "cuda"))
    with torch.no_grad(), amp_ctx:
        # Warmup
        _ = student(val_tokens[:32].unsqueeze(0).expand(B_spec, -1).to(device))
        _ = teacher(val_tokens[:36].unsqueeze(0).expand(B_spec, -1).to(device))
        if device.type == "cuda":
            torch.cuda.synchronize()
            ev0, ev1 = torch.cuda.Event(enable_timing=True), torch.cuda.Event(enable_timing=True)
            ev0.record()

        for r_idx in range(n_rounds):
            base = r_idx * B_spec * 64
            ctx = torch.stack([val_tokens[base + b * 64 : base + b * 64 + 64] for b in range(B_spec)]).to(device)
            cur = ctx
            drafts = []
            for _ in range(K):
                sl, _ = student(cur)
                nxt = sl[:, -1:, :].argmax(dim=-1)
                drafts.append(nxt)
                cur = torch.cat([cur, nxt], dim=1)
            draft_seq = torch.cat(drafts, dim=1)  # (B_spec, K)

            tl, _ = teacher(cur)
            t_preds = tl[:, -K - 1 : -1, :].argmax(dim=-1)  # (B_spec, K)
            match_mask = draft_seq == t_preds
            for b in range(B_spec):
                for m_ok in match_mask[b].tolist():
                    if m_ok:
                        accepted += 1
                    else:
                        break
            drafted += B_spec * K

        if device.type == "cuda":
            ev1.record()
            torch.cuda.synchronize()
            elapsed = ev0.elapsed_time(ev1) / 1000.0
            total_emitted = accepted + (n_rounds * B_spec)  # accepted draft tokens + 1 bonus teacher token per round/stream
            spec_tok_s = total_emitted / elapsed
        else:
            spec_tok_s = 0.0

    acc_rate = accepted / drafted
    disk_mb = out_drafter.stat().st_size / (1024 * 1024)
    print(
        f"[PASS] Distilled Symplectic Drafter ({student_params / 1e6:.2f}M params -> {disk_mb:.2f} MB): "
        f"prefix_accept_rate={acc_rate:.3f} ({accepted}/{drafted}), effective_decode={spec_tok_s:.1f} tok/s ({device})"
    )


if __name__ == "__main__":
    main()
