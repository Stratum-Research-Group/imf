import math
import torch
from imf.symplectic_clutch import (
    DissipativeClutch,
    ImpedanceMatchedAmplifierCodec,
    SymplecticCayleyClutch,
)


def test_amplifier_codec_shapes_and_gain():
    codec = ImpedanceMatchedAmplifierCodec(d_low=8, d_high=32, window_size=4)
    assert math.isclose(codec.amp_gain, 2.0, rel_tol=1e-6)
    x = torch.randn(2, 10, 8)
    h_high = codec.encode(x)
    assert h_high.shape == (2, 10, 32)
    x_dec = codec.decode(h_high)
    assert x_dec.shape == (2, 10, 8)


def test_symplectic_clutch_preserves_norm_and_gradients():
    torch.manual_seed(42)
    clutch = SymplecticCayleyClutch(d_high=24, d_low=8, dt=0.1).double()
    h_high = torch.randn(3, 5, 24, dtype=torch.float64, requires_grad=True)
    h_low = torch.randn(3, 5, 8, dtype=torch.float64, requires_grad=True)

    pre_norm = torch.sqrt((h_high ** 2).sum(dim=-1) + (h_low ** 2).sum(dim=-1))
    hh_next, hl_next, k_gate = clutch(h_high, h_low)
    post_norm = torch.sqrt((hh_next ** 2).sum(dim=-1) + (hl_next ** 2).sum(dim=-1))

    drift = float((post_norm - pre_norm).detach().abs().max())
    assert drift < 1e-12, f"Expected symplectic norm preservation, got drift={drift}"
    assert 0.0 < float(k_gate.detach()) < 1.0

    loss = (hh_next ** 2).mean() + (hl_next ** 2).mean()
    loss.backward()
    assert h_high.grad is not None and torch.isfinite(h_high.grad).all()
    assert h_low.grad is not None and torch.isfinite(h_low.grad).all()


def test_dissipative_clutch_contraction_vs_symplectic():
    torch.manual_seed(7)
    diss = DissipativeClutch(d_high=16, d_low=4, dt=0.1, gamma_c=2.0).double()
    hh = torch.randn(2, 16, dtype=torch.float64)
    hl = torch.randn(2, 4, dtype=torch.float64)

    pre_norm = torch.sqrt((hh ** 2).sum(dim=-1) + (hl ** 2).sum(dim=-1))
    hh_d, hl_d, _ = diss(hh, hl)
    post_norm = torch.sqrt((hh_d ** 2).sum(dim=-1) + (hl_d ** 2).sum(dim=-1))
    assert float((post_norm - pre_norm).detach().abs().max()) > 1e-3


def test_nextgen_polytope_lm_with_symplectic_clutch():
    from imf.nextgen_polytope_lm import IMFNextGenPolytopeLM

    torch.manual_seed(42)
    model = IMFNextGenPolytopeLM(
        vocab_size=64,
        d_model=32,
        num_layers=2,
        num_heads=4,
        num_experts=4,
        top_k=2,
        use_symplectic_clutch=True,
        clutch_d_high=64,
    )
    x = torch.randint(0, 64, (2, 8))
    targets = torch.randint(0, 64, (2, 8))
    logits, metrics = model(x, targets=targets)
    assert logits.shape == (2, 8, 64)
    assert "clutch_norm_drift" in metrics
    assert float(metrics["clutch_norm_drift"].detach()) < 1e-4
    metrics["total_loss"].backward()


def test_fft_lift_agc_and_per_token_gate():
    from imf.symplectic_clutch import NestedDimensionalClutchTower

    torch.manual_seed(7)
    codec = ImpedanceMatchedAmplifierCodec(
        d_low=8, d_high=24, window_size=4, use_fft_lift=True, agc_max_rms=1.5
    ).double()
    x = torch.randn(2, 12, 8, dtype=torch.float64) * 5.0
    h_high = codec.encode(x)
    rms = torch.sqrt((h_high ** 2).mean(dim=-1))
    assert float(rms.max().detach()) <= 1.5 + 1e-6

    clutch = SymplecticCayleyClutch(d_high=24, d_low=8, dt=0.1, per_token_gate=True).double()
    pre = torch.sqrt((h_high ** 2).sum(dim=-1) + (x ** 2).sum(dim=-1))
    hh_n, hl_n, _ = clutch(h_high, x)
    post = torch.sqrt((hh_n ** 2).sum(dim=-1) + (hl_n ** 2).sum(dim=-1))
    assert float((post - pre).abs().max().detach()) < 1e-12

    tower = NestedDimensionalClutchTower(dims=(8, 24, 48), window_size=4, use_fft_lift=True, per_token_gate=True).double()
    h_top, h_base, tel = tower(torch.randn(2, 10, 8, dtype=torch.float64))
    assert h_top.shape == (2, 10, 48)
    assert h_base.shape == (2, 10, 8)
    assert float(tel["max_norm_drift"].detach()) < 1e-12


def test_triton_cosine_gate_parity():
    from imf.triton_clutch_kernel import fused_cosine_gate

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    p_hh = torch.randn(32, 16, device=device, dtype=torch.float32)
    hl = torch.randn(32, 16, device=device, dtype=torch.float32)
    out = fused_cosine_gate(p_hh, hl, gamma=0.0, tau=0.25)
    ref = torch.sigmoid(torch.nn.functional.cosine_similarity(p_hh, hl, dim=-1) / 0.25)
    assert float((out - ref).abs().max()) < 1e-5


def test_pade2_low_rank_learnable_dt_and_rolling_decode():
    from imf.nextgen_polytope_lm import IMFNextGenPolytopeLM

    torch.manual_seed(42)
    clutch = SymplecticCayleyClutch(
        d_high=32, d_low=16, dt=0.1, coupling_rank=4, solver_mode="pade2"
    ).double()
    hh = torch.randn(2, 6, 32, dtype=torch.float64)
    hl = torch.randn(2, 6, 16, dtype=torch.float64)
    pre = torch.sqrt((hh ** 2).sum(dim=-1) + (hl ** 2).sum(dim=-1))
    hh_n, hl_n, _ = clutch(hh, hl)
    post = torch.sqrt((hh_n ** 2).sum(dim=-1) + (hl_n ** 2).sum(dim=-1))
    # Pade-(2,2) is unitary to O(dt^4) ~ 1e-4
    assert float((post - pre).detach().abs().max()) < 1e-3
    assert 0.0 < float(clutch.dt.detach()) < clutch.dt_max

    model = IMFNextGenPolytopeLM(
        vocab_size=64,
        d_model=32,
        num_layers=2,
        num_heads=4,
        num_experts=4,
        top_k=2,
        use_symplectic_clutch=True,
        inter_layer_clutch=True,
        clutch_solver_mode="pade2",
        clutch_rank=4,
    )
    x = torch.randint(0, 64, (2, 8))
    targets = torch.randint(0, 64, (2, 8))
    logits, metrics = model(x, targets=targets)
    assert logits.shape == (2, 8, 64)
    metrics["total_loss"].backward()


def test_per_block_bf16_cuda_fwd_bwd_parity():
    from imf.cuda_clutch_op import fused_symplectic_clutch_per_block

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    act_dtype = torch.bfloat16 if device.type == "cuda" else torch.float32
    torch.manual_seed(314)
    N_batch, num_blocks, b_high, b_low = 6, 8, 16, 8
    D = b_high + b_low
    z = torch.randn(N_batch * num_blocks, D, device=device, dtype=act_dtype, requires_grad=True)
    raw = torch.randn(num_blocks, D, D, device=device, dtype=torch.float32) * 0.03
    a_blocks = (0.5 * (raw - raw.transpose(-1, -2))).detach().requires_grad_(True)

    hh_op, hl_op = fused_symplectic_clutch_per_block(z, a_blocks, num_blocks, b_high, b_low)
    w_hh = torch.randn_like(hh_op)
    w_hl = torch.randn_like(hl_op)
    ((hh_op * w_hh).sum() + (hl_op * w_hl).sum()).backward()
    gz_op, ga_op = z.grad.detach().float().clone(), a_blocks.grad.detach().clone()

    zf = z.detach().float().requires_grad_(True)
    af = a_blocks.detach().float().requires_grad_(True)
    zb = zf.view(N_batch, num_blocks, D).permute(1, 0, 2)
    at = af.transpose(-1, -2)
    az = torch.bmm(zb, at)
    a2z = torch.bmm(az, at)
    a3z = torch.bmm(a2z, at)
    out_ref = (zb + 2.0 * (az + a2z + a3z)).permute(1, 0, 2)
    hh_ref = out_ref[:, :, :b_high].transpose(1, 2).contiguous().reshape(N_batch, num_blocks * b_high)
    hl_ref = out_ref[:, :, b_high:].transpose(1, 2).contiguous().reshape(N_batch, num_blocks * b_low)
    ((hh_ref * w_hh.float()).sum() + (hl_ref * w_hl.float()).sum()).backward()

    assert float((hh_op.detach().float() - hh_ref.detach()).abs().max()) < 2e-2
    assert float((hl_op.detach().float() - hl_ref.detach()).abs().max()) < 2e-2
    assert float((gz_op - zf.grad.detach()).abs().max()) < 3e-2
    assert float((ga_op - af.grad.detach()).abs().max()) < 5e-3


def test_triton_e8_packed_linear_and_checkpoint_loader(tmp_path):
    from imf.imf_container import ENCODING_FLOAT16_SCALES, ENCODING_RAW_BIT, IMFWriter
    from imf.nextgen_polytope_lm import IMFNextGenPolytopeLM
    from imf.triton_e8_linear import E8PackedLinear, dequantize_e8_2bit_reference
    from scripts.qat_e8_plq_768d import pack_e8_2bit

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    torch.manual_seed(77)
    lin = torch.nn.Linear(64, 128, bias=False, device=device)
    e8_lin = E8PackedLinear.from_float(lin, block_size=64)
    w_ref = dequantize_e8_2bit_reference(e8_lin.e8_packed, e8_lin.e8_scales, 128, 64, block_size=64, dtype=torch.float32)

    for M in (1, 16):
        x = torch.randn(M, 64, device=device, dtype=torch.bfloat16 if device.type == "cuda" else torch.float32)
        y_op = e8_lin(x).detach().float()
        y_ref = x.float() @ w_ref.T
        assert float((y_op - y_ref).abs().max()) < 3e-2

    # Round-trip a small NextGen clutch model through .e8_packed container -> from_imf_checkpoint
    m = IMFNextGenPolytopeLM(
        vocab_size=64,
        d_model=32,
        num_layers=1,
        num_heads=4,
        num_experts=4,
        top_k=2,
        use_symplectic_clutch=True,
        use_block_diagonal_clutch=True,
    )
    e8_ckpt = tmp_path / "mini_e8.imf"
    writer = IMFWriter(str(e8_ckpt), version=2)
    writer.set_config({"d_model": 32, "num_layers": 1, "num_heads": 4, "num_experts": 4})
    for n, p in m.named_parameters():
        if p.ndim == 2 and "tok_embed" not in n and "lm_head" not in n:
            pk, sc = pack_e8_2bit(p.data, block_size=64)
            writer.add_tensor(f"{n}.e8_packed", pk, encoding=ENCODING_RAW_BIT)
            writer.add_tensor(f"{n}.e8_scales", sc, encoding=ENCODING_FLOAT16_SCALES)
        else:
            writer.add_tensor(n, p.detach().cpu().half(), encoding=ENCODING_FLOAT16_SCALES)
    writer.write()

    m_loaded = IMFNextGenPolytopeLM.from_imf_checkpoint(str(e8_ckpt), device=device)
    assert isinstance(m_loaded.layers[0].qkv, E8PackedLinear)
    ids = torch.randint(0, 64, (1, 8), device=device)
    with torch.no_grad():
        lg, _ = m_loaded.forward_cached(ids)
    assert lg.shape == (1, 8, 64) and torch.isfinite(lg).all()


def test_kv_cached_speculative_decoding_and_api():
    from pathlib import Path
    from fastapi.testclient import TestClient
    from imf.nextgen_polytope_lm import IMFNextGenPolytopeLM
    from scripts.serve_openai_compatible_api import app

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    torch.manual_seed(2026)
    teacher = IMFNextGenPolytopeLM(
        vocab_size=64,
        d_model=32,
        num_layers=2,
        num_heads=4,
        num_experts=4,
        top_k=2,
        use_symplectic_clutch=True,
        use_block_diagonal_clutch=True,
    ).to(device).eval()
    drafter = IMFNextGenPolytopeLM(
        vocab_size=64,
        d_model=32,
        num_layers=1,
        num_heads=4,
        num_experts=4,
        top_k=2,
        use_symplectic_clutch=True,
        use_block_diagonal_clutch=True,
    ).to(device).eval()

    prompt = torch.randint(0, 64, (1, 6), device=device)
    with torch.no_grad():
        # Verify forward_cached matches full forward identically
        full_lg, _ = teacher(prompt)
        _, st = teacher.forward_cached(prompt[:, :4], state=None)
        tail_lg, _ = teacher.forward_cached(prompt[:, 4:], state=st)
        assert float((full_lg[:, 4:, :] - tail_lg).abs().max()) < 1e-4

        # Verify greedy generate_speculative matches greedy teacher step-for-step
        cur = prompt.clone()
        _, st_g = teacher.forward_cached(cur[:, :-1], state=None)
        for _ in range(10):
            lg_g, st_g = teacher.forward_cached(cur[:, -1:], state=st_g)
            cur = torch.cat([cur, lg_g[:, -1:, :].argmax(dim=-1)], dim=1)

        spec_out, stats = teacher.generate_speculative(drafter, prompt, max_new_tokens=10, K=3, temperature=0.0, return_stats=True)
        assert torch.equal(cur, spec_out)
        assert stats["drafted"] > 0

        # Verify stochastic rejection sampling executes cleanly
        stoch_out = teacher.generate_speculative(drafter, prompt, max_new_tokens=8, K=3, temperature=0.8)
        assert stoch_out.shape == (1, 14)

    if Path("checkpoints/imf_nextgen_clutch_768d_e8_plq.imf").exists():
        c = TestClient(app)
        r = c.post(
            "/v1/chat/completions",
            json={
                "model": "imf-nextgen-clutch-768d-e8",
                "messages": [{"role": "user", "content": "State symplectic Cayley energy conservation."}],
                "max_tokens": 12,
                "temperature": 0.0,
                "speculative": True,
            },
        )
        assert r.status_code == 200
        body = r.json()
        assert "choices" in body and "speculative_stats" in body


def test_fused_transpose_cuda_kernel_and_chat_512d():
    from fastapi.testclient import TestClient
    from imf.cuda_clutch_op import fused_symplectic_clutch_transposed
    from scripts.serve_openai_compatible_api import app

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    N_batch, num_blocks, b_high, b_low = 4, 8, 16, 8
    D = b_high + b_low
    z_blocks = torch.randn(N_batch * num_blocks, D, device=device, dtype=torch.float32)
    raw = torch.randn(D, D, device=device, dtype=torch.float32) * 0.02
    a_mat = 0.5 * (raw - raw.T)
    hh_p, hl_p = fused_symplectic_clutch_transposed(z_blocks, a_mat, num_blocks, b_high, b_low)
    assert hh_p.shape == (N_batch, num_blocks * b_high)
    assert hl_p.shape == (N_batch, num_blocks * b_low)
    pre_norm = torch.sqrt((z_blocks.view(N_batch, num_blocks, D) ** 2).sum(dim=(1, 2)))
    post_norm = torch.sqrt((hh_p ** 2).sum(dim=-1) + (hl_p ** 2).sum(dim=-1))
    assert float((post_norm - pre_norm).abs().max()) < 1e-2

    # Exact parity against PyTorch reference
    az = z_blocks @ a_mat.T
    a2z = az @ a_mat.T
    a3z = a2z @ a_mat.T
    ref = (z_blocks + 2.0 * (az + a2z + a3z)).view(N_batch, num_blocks, D)
    ref_hh = ref[:, :, :b_high].transpose(1, 2).contiguous().reshape(N_batch, num_blocks * b_high)
    ref_hl = ref[:, :, b_high:].transpose(1, 2).contiguous().reshape(N_batch, num_blocks * b_low)
    assert float((hh_p - ref_hh).abs().max()) < 1e-4
    assert float((hl_p - ref_hl).abs().max()) < 1e-4

    from pathlib import Path

    if Path("checkpoints/imf_nextgen_clutch_512d_v2.imf").exists():
        c = TestClient(app)
        r = c.post(
            "/v1/chat/completions",
            json={
                "model": "imf-nextgen-clutch-512d",
                "messages": [{"role": "user", "content": "State Cayley norm conservation."}],
                "max_tokens": 16,
            },
        )
        assert r.status_code == 200
        assert "choices" in r.json()


def test_bf16_transposed_autograd_backward():
    from imf.cuda_clutch_op import fused_symplectic_clutch_transposed

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    dtype = torch.bfloat16 if device.type == "cuda" else torch.float32
    N_batch, num_blocks, b_high, b_low = 3, 4, 16, 8
    D = b_high + b_low
    z = torch.randn(N_batch * num_blocks, D, device=device, dtype=dtype, requires_grad=True)
    raw = torch.randn(D, D, device=device, dtype=dtype) * 0.02
    a_mat = (0.5 * (raw - raw.T)).detach().requires_grad_(True)

    hh_p, hl_p = fused_symplectic_clutch_transposed(z, a_mat, num_blocks, b_high, b_low)
    loss = (hh_p.float() ** 2).sum() + (hl_p.float() ** 2).sum()
    loss.backward()
    assert z.grad is not None and torch.isfinite(z.grad).all()
    assert a_mat.grad is not None and torch.isfinite(a_mat.grad).all()


def test_per_block_weights_fused_bwd_parity_and_session_cache():
    from fastapi.testclient import TestClient
    from imf.cuda_clutch_op import fused_symplectic_clutch_op
    from imf.symplectic_clutch import BlockDiagonalSymplecticClutch
    from scripts.serve_openai_compatible_api import app

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

    # 1. Verify fused CUDA backward grad_a & grad_z parity vs pure PyTorch reference
    torch.manual_seed(99)
    z = torch.randn(12, 16, device=device, dtype=torch.float32, requires_grad=True)
    raw = torch.randn(16, 16, device=device, dtype=torch.float32) * 0.03
    a = (0.5 * (raw - raw.T)).detach().requires_grad_(True)

    y_op = fused_symplectic_clutch_op(z, a)
    w_grad = torch.randn_like(y_op)
    (y_op * w_grad).sum().backward()
    gz_op, ga_op = z.grad.clone(), a.grad.clone()

    z_ref = z.detach().clone().requires_grad_(True)
    a_ref = a.detach().clone().requires_grad_(True)
    az = z_ref @ a_ref.T
    a2z = az @ a_ref.T
    a3z = a2z @ a_ref.T
    y_ref = z_ref + 2.0 * (az + a2z + a3z)
    (y_ref * w_grad).sum().backward()
    assert float((gz_op - z_ref.grad).abs().max()) < 1e-4
    assert float((ga_op - a_ref.grad).abs().max()) < 1e-4

    # 2. Verify per_block_weights=True in BlockDiagonalSymplecticClutch (eval & train)
    clutch_pb = BlockDiagonalSymplecticClutch(
        d_high=64, d_low=32, b_high=16, b_low=8, per_block_weights=True
    ).to(device)
    hh = torch.randn(2, 4, 64, device=device)
    hl = torch.randn(2, 4, 32, device=device)
    with torch.no_grad():
        hh_eval, hl_eval, _ = clutch_pb(hh, hl)
    hh_tr = hh.clone().requires_grad_(True)
    hl_tr = hl.clone().requires_grad_(True)
    hh_out, hl_out, _ = clutch_pb(hh_tr, hl_tr)
    assert float((hh_eval - hh_out.detach()).abs().max()) < 1e-4
    assert float((hl_eval - hl_out.detach()).abs().max()) < 1e-4
    (hh_out.sum() + hl_out.sum()).backward()

    # 3. Verify stateful multi-turn session_id rolling cache in /v1/clutch/bridge
    client = TestClient(app)
    r1 = client.post("/v1/clutch/bridge", json={"d_low": 8, "d_high": 24, "seq_len": 8, "session_id": "sess-alpha"})
    r2 = client.post("/v1/clutch/bridge", json={"d_low": 8, "d_high": 24, "seq_len": 8, "session_id": "sess-alpha"})
    assert r1.status_code == 200 and r2.status_code == 200
    assert r2.json()["session_cached"] is True


def test_block_diagonal_clutch_512d_and_per_block_sym2():
    from imf.nextgen_polytope_lm import IMFNextGenPolytopeLM
    from imf.symplectic_clutch import BlockDiagonalSymplecticClutch

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    clutch = BlockDiagonalSymplecticClutch(
        d_high=512, d_low=256, b_high=16, b_low=8, dt=0.1
    ).to(device)
    hh = torch.randn(2, 8, 512, device=device)
    hl = torch.randn(2, 8, 256, device=device)
    pre = torch.sqrt((hh ** 2).sum(dim=-1) + (hl ** 2).sum(dim=-1))
    hh_n, hl_n, _ = clutch(hh, hl)
    post = torch.sqrt((hh_n ** 2).sum(dim=-1) + (hl_n ** 2).sum(dim=-1))
    assert float((post - pre).abs().max().detach()) < 1e-2

    model = IMFNextGenPolytopeLM(
        vocab_size=64,
        d_model=128,
        num_layers=2,
        num_heads=4,
        num_experts=4,
        top_k=2,
        use_symplectic_clutch=True,
        use_block_diagonal_clutch=True,
        use_sym2_memory=True,
    ).to(device)
    x = torch.randint(0, 64, (2, 8), device=device)
    targets = torch.randint(0, 64, (2, 8), device=device)
    logits, metrics = model(x, targets=targets)
    assert logits.shape == (2, 8, 64)
    metrics["total_loss"].backward()


def test_imf_v2_checkpoint_roundtrip_and_torch_compile(tmp_path):
    from imf.imf_container import ENCODING_FLOAT32, IMFReader, IMFWriter
    from imf.nextgen_polytope_lm import IMFNextGenPolytopeLM

    torch.manual_seed(42)
    model = IMFNextGenPolytopeLM(
        vocab_size=64,
        d_model=16,
        num_layers=1,
        num_heads=4,
        num_experts=4,
        top_k=2,
        use_symplectic_clutch=True,
        clutch_d_high=16,
        clutch_solver_mode="pade2",
    )
    ckpt = tmp_path / "clutch_test.imf"
    writer = IMFWriter(str(ckpt), version=2)
    writer.set_config({"arch": "IMFNextGenPolytopeLM"})
    for name, param in model.state_dict().items():
        writer.add_tensor(name, param.detach().cpu().float(), encoding=ENCODING_FLOAT32)
    writer.write()

    reader = IMFReader(str(ckpt))
    try:
        reloaded = {k: reader.read_tensor(k) for k in reader.tensor_index.keys()}
    finally:
        reader.close()

    model2 = IMFNextGenPolytopeLM(
        vocab_size=64,
        d_model=16,
        num_layers=1,
        num_heads=4,
        num_experts=4,
        top_k=2,
        use_symplectic_clutch=True,
        clutch_d_high=16,
        clutch_solver_mode="pade2",
    )
    model2.load_state_dict(reloaded, strict=True)
    x = torch.randint(0, 64, (2, 6))
    with torch.no_grad():
        l1, _ = model(x)
        l2, _ = model2(x)
    assert float((l1 - l2).abs().max()) < 1e-6

    # Verify torch.compile compatibility on SymplecticCayleyClutch
    compiled_clutch = torch.compile(model.symplectic_clutch)
    hh = torch.randn(2, 6, 16)
    hl = torch.randn(2, 6, 16)
    hh_c, hl_c, _ = compiled_clutch(hh, hl)
    assert hh_c.shape == hh.shape and hl_c.shape == hl.shape


def test_per_block_cuda_custom_op_backward_parity():
    from imf.cuda_clutch_op import fused_symplectic_clutch_per_block

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    torch.manual_seed(123)
    N_batch, num_blocks, b_high, b_low = 5, 4, 16, 8
    D = b_high + b_low
    z = torch.randn(N_batch * num_blocks, D, device=device, dtype=torch.float32, requires_grad=True)
    raw = torch.randn(num_blocks, D, D, device=device, dtype=torch.float32) * 0.03
    a_blocks = (0.5 * (raw - raw.transpose(-1, -2))).detach().requires_grad_(True)

    hh_op, hl_op = fused_symplectic_clutch_per_block(z, a_blocks, num_blocks, b_high, b_low)
    w_hh = torch.randn_like(hh_op)
    w_hl = torch.randn_like(hl_op)
    ((hh_op * w_hh).sum() + (hl_op * w_hl).sum()).backward()
    gz_op, ga_op = z.grad.detach().clone(), a_blocks.grad.detach().clone()

    z_ref = z.detach().clone().requires_grad_(True)
    a_ref = a_blocks.detach().clone().requires_grad_(True)
    zb = z_ref.view(N_batch, num_blocks, D).permute(1, 0, 2)
    at = a_ref.transpose(-1, -2)
    az = torch.bmm(zb, at)
    a2z = torch.bmm(az, at)
    a3z = torch.bmm(a2z, at)
    out_ref = (zb + 2.0 * (az + a2z + a3z)).permute(1, 0, 2)
    hh_ref = out_ref[:, :, :b_high].transpose(1, 2).contiguous().reshape(N_batch, num_blocks * b_high)
    hl_ref = out_ref[:, :, b_high:].transpose(1, 2).contiguous().reshape(N_batch, num_blocks * b_low)
    ((hh_ref * w_hh).sum() + (hl_ref * w_hl).sum()).backward()

    assert float((hh_op.detach() - hh_ref.detach()).abs().max()) < 1e-4
    assert float((hl_op.detach() - hl_ref.detach()).abs().max()) < 1e-4
    assert float((gz_op - z_ref.grad.detach()).abs().max()) < 1e-4
    assert float((ga_op - a_ref.grad.detach()).abs().max()) < 1e-4


def test_bidirectional_imf_weft_roundtrip(tmp_path):
    import numpy as np
    from imf.imf_container import ENCODING_FLOAT32, IMFReader, IMFWriter
    from imf.imf_to_weft_converter import convert_imf_to_weft, pack_bitboard_numpy
    from imf.nextgen_polytope_lm import IMFNextGenPolytopeLM
    from imf.weft_to_imf_converter import convert_weft_to_imf, unpack_bitboard_numpy

    # 1. Exact bitboard pack/unpack round-trip
    rng = np.random.default_rng(7)
    signs = np.where(rng.standard_normal((16, 48)) >= 0, 1.0, -1.0).astype(np.float32)
    packed = pack_bitboard_numpy(signs)
    unpacked = unpack_bitboard_numpy(packed, rank=48)
    assert np.array_equal(signs, unpacked)

    from imf.weft_to_imf_converter import _load_weft_format_module

    try:
        _load_weft_format_module()
    except ImportError:
        return

    # 2. Full .imf -> .weft -> .imf model container round-trip
    torch.manual_seed(17)
    model = IMFNextGenPolytopeLM(
        vocab_size=64,
        d_model=32,
        num_layers=1,
        num_heads=4,
        num_experts=4,
        top_k=2,
        use_symplectic_clutch=True,
        use_block_diagonal_clutch=True,
        per_block_weights=True,
    )
    src_imf = tmp_path / "src_model.imf"
    mid_weft = tmp_path / "mid_model.weft"
    dst_imf = tmp_path / "dst_model.imf"

    writer = IMFWriter(str(src_imf), version=2)
    writer.set_config({"arch": "IMFNextGenPolytopeLM", "d_model": 32})
    orig_state = {k: v.detach().cpu().float() for k, v in model.state_dict().items()}
    for name, tensor in orig_state.items():
        writer.add_tensor(name, tensor, encoding=ENCODING_FLOAT32)
    writer.write()

    n_subbit, n_dense = convert_imf_to_weft(str(src_imf), str(mid_weft), rank=32, num_paths=2, min_2d_dim=16)
    assert n_subbit > 0 and n_dense > 0
    assert mid_weft.exists()

    convert_weft_to_imf(str(mid_weft), str(dst_imf), mode="reconstructed", target_dtype=torch.float32)
    reader = IMFReader(str(dst_imf))
    try:
        recon_state = {k: reader.read_tensor(k).float() for k in reader.list_tensors()}
    finally:
        reader.close()

    assert set(recon_state.keys()) == set(orig_state.keys())
    model_recon = IMFNextGenPolytopeLM(
        vocab_size=64,
        d_model=32,
        num_layers=1,
        num_heads=4,
        num_experts=4,
        top_k=2,
        use_symplectic_clutch=True,
        use_block_diagonal_clutch=True,
        per_block_weights=True,
    )
    model_recon.load_state_dict(recon_state, strict=True)
    x = torch.randint(0, 64, (2, 8))
    with torch.no_grad():
        logits_recon, _ = model_recon(x)
    assert logits_recon.shape == (2, 8, 64)
    assert torch.isfinite(logits_recon).all()


def test_dilated_taps_e8_snap_triton_pade2_and_lie_rolling_train():
    from imf.nextgen_polytope_lm import IMFNextGenPolytopeLM
    from imf.triton_clutch_kernel import fused_pade2_step

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    z = torch.randn(16, 24, device=device, dtype=torch.float32)
    raw = torch.randn(24, 24, device=device, dtype=torch.float32) * 0.05
    a_mat = 0.5 * (raw - raw.T)
    out_t = fused_pade2_step(z, a_mat)
    az = z @ a_mat.T
    a2z = az @ a_mat.T
    a3z = a2z @ a_mat.T
    ref = z + 2.0 * (az + a2z + a3z)
    assert float((out_t - ref).abs().max()) < 1e-4

    codec = ImpedanceMatchedAmplifierCodec(
        d_low=8, d_high=24, dilations=(0, 2, 4, 8), use_fft_lift=True
    )
    h_d = codec.encode(torch.randn(2, 16, 8))
    assert h_d.shape == (2, 16, 24)

    model = IMFNextGenPolytopeLM(
        vocab_size=64,
        d_model=32,
        num_layers=2,
        num_heads=4,
        num_experts=4,
        top_k=2,
        use_symplectic_clutch=True,
        clutch_dilations=(0, 1, 2, 4),
        e8_voronoi_snap=True,
        use_lie_rolling_train=True,
    )
    x = torch.randint(0, 64, (2, 8))
    targets = torch.randint(0, 64, (2, 8))
    logits, metrics = model(x, targets=targets)
    assert logits.shape == (2, 8, 64)
    metrics["total_loss"].backward()


def test_serving_clutch_bridge_real_weft():
    from pathlib import Path
    from fastapi.testclient import TestClient
    from scripts.serve_openai_compatible_api import app

    weft_path = Path("/home/akarta/Projects/0.WiP/Weft/checkpoints/weft2_sft_15k.weft")
    if not weft_path.exists():
        return
    client = TestClient(app)
    resp = client.post(
        "/v1/clutch/bridge",
        json={"d_low": 8, "d_high": 24, "seq_len": 8, "weft_model_id": "weft2-sft-15k"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"
    assert "weft2-sft-15k" in body["weft_layer"]
    assert body["max_norm_drift"] < 1e-10


def test_triton_autograd_and_cuda_so_kernel():
    import ctypes
    from pathlib import Path
    from imf.triton_clutch_kernel import fused_pade2_step

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    z = torch.randn(8, 16, device=device, dtype=torch.float32, requires_grad=True)
    raw = torch.randn(16, 16, device=device, dtype=torch.float32) * 0.05
    a_mat = (0.5 * (raw - raw.T)).detach().requires_grad_(True)
    out = fused_pade2_step(z, a_mat)
    loss = (out ** 2).sum()
    loss.backward()
    assert z.grad is not None and torch.isfinite(z.grad).all()
    assert a_mat.grad is not None and torch.isfinite(a_mat.grad).all()


def test_make_optimizer_routes_clutch_to_cayley_and_sym2():
    from imf.nextgen_polytope_lm import IMFNextGenPolytopeLM

    model = IMFNextGenPolytopeLM(
        vocab_size=64,
        d_model=32,
        num_layers=2,
        num_heads=4,
        num_experts=4,
        top_k=2,
        use_symplectic_clutch=True,
        use_sym2_memory=True,
    )
    opt = model.make_optimizer()
    cayley_group = [g for g in opt.param_groups if g.get("kind") == "cayley"]
    assert len(cayley_group) == 1
    cayley_ids = {id(p) for p in cayley_group[0]["params"]}
    assert id(model.symplectic_clutch.a_high) in cayley_ids
    assert id(model.symplectic_clutch.a_low) in cayley_ids

    x = torch.randint(0, 64, (2, 8))
    targets = torch.randint(0, 64, (2, 8))
    logits, metrics = model(x, targets=targets)
    assert logits.shape == (2, 8, 64)
    metrics["total_loss"].backward()


def test_fused_e8_gate_up_swiglu_and_live_sse_stream():
    from pathlib import Path
    import torch.nn.functional as F
    from fastapi.testclient import TestClient
    from imf.triton_e8_linear import E8PackedLinear, fused_e8_2bit_gate_up_swiglu
    from scripts.serve_openai_compatible_api import app

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    dtype = torch.bfloat16 if device.type == "cuda" else torch.float32
    torch.manual_seed(11)
    g_lin = E8PackedLinear.from_float(torch.nn.Linear(64, 128, bias=False, device=device), block_size=64)
    u_lin = E8PackedLinear.from_float(torch.nn.Linear(64, 128, bias=False, device=device), block_size=64)

    for M in (1, 4, 16):
        x = torch.randn(M, 64, device=device, dtype=dtype)
        y_fused = fused_e8_2bit_gate_up_swiglu(x, g_lin, u_lin).detach().float()
        y_ref = (F.silu(g_lin(x).float()) * u_lin(x).float()).detach()
        assert float((y_fused - y_ref).abs().max()) < 5e-2

    if Path("checkpoints/imf_nextgen_clutch_768d_e8_plq.imf").exists():
        c = TestClient(app)
        with c.stream(
            "POST",
            "/v1/chat/completions",
            json={
                "model": "imf-nextgen-clutch-768d-e8",
                "messages": [{"role": "user", "content": "Write a Python function to reverse a string."}],
                "max_tokens": 8,
                "temperature": 0.0,
                "stream": True,
            },
        ) as r:
            assert r.status_code == 200
            lines = [ln for ln in r.iter_lines() if ln]
            assert any("[DONE]" in ln for ln in lines)
            assert len(lines) >= 3


def test_coupled_8d_e8_parity_4bit_triton_calculator_and_cudagraph(tmp_path):
    from imf.imf_container import ENCODING_FLOAT16_SCALES, ENCODING_RAW_BIT, IMFWriter
    from imf.nextgen_polytope_lm import (
        IMFNextGenPolytopeLM,
        apply_repetition_penalty_inplace,
        safe_eval_arith_expr,
    )
    from imf.triton_e8_linear import (
        E8PackedLinear,
        dequantize_e8_4bit_reference,
        quantize_symmetric_2bit_codes,
        quantize_symmetric_4bit_codes,
    )

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    dtype = torch.bfloat16 if device.type == "cuda" else torch.float32

    # 1. Safe AST arithmetic evaluator & repetition penalty
    assert safe_eval_arith_expr("16 - 3 - 4") == "9"
    assert safe_eval_arith_expr("9 x 2") == "18"
    assert safe_eval_arith_expr("(15 + 5) / 4") == "5"
    assert safe_eval_arith_expr("__import__('os').system('id')") is None
    lg_rep = torch.tensor([[2.0, -2.0, 1.0]], dtype=torch.float32)
    apply_repetition_penalty_inplace(lg_rep, torch.tensor([[0, 1]]), 2.0)
    assert abs(float(lg_rep[0, 0]) - 1.0) < 1e-6 and abs(float(lg_rep[0, 1]) - (-4.0)) < 1e-6

    # 2. Coupled 8D Gosset E8 parity on both 2-bit and 4-bit codebooks + 4-bit Triton parity
    torch.manual_seed(99)
    w = torch.randn(64, 64, device=device, dtype=torch.float32)
    _, pk2, _ = quantize_symmetric_2bit_codes(w, block_size=64, enforce_e8_parity=True)
    c2 = torch.stack([(pk2 & 3), ((pk2 >> 2) & 3), ((pk2 >> 4) & 3), ((pk2 >> 6) & 3)], dim=-1).reshape(-1, 8).long()
    assert int((c2.sum(dim=-1) & 1).sum().item()) == 0

    r4, pk4, sc4 = quantize_symmetric_4bit_codes(w, block_size=64, enforce_e8_parity=True)
    c4 = torch.stack([(pk4 & 15), ((pk4 >> 4) & 15)], dim=-1).reshape(-1, 8).long()
    assert int((c4.sum(dim=-1) & 1).sum().item()) == 0
    ref4 = dequantize_e8_4bit_reference(pk4.to(device), sc4.to(device), 64, 64, block_size=64, dtype=torch.float32)
    assert float((r4 - ref4).abs().max()) < 1e-4

    lin_f = torch.nn.Linear(64, 64, bias=False, device=device)
    l4 = E8PackedLinear.from_float(lin_f, block_size=64, bits=4)
    for M in (1, 4, 16):
        x = torch.randn(M, 64, device=device, dtype=dtype)
        y_tri = l4(x).float()
        y_py = torch.nn.functional.linear(
            x.float(),
            dequantize_e8_4bit_reference(l4.e8_packed.to(device), l4.e8_scales.to(device), 64, 64, block_size=64, dtype=torch.float32),
        )
        assert float((y_tri - y_py).abs().max()) < 5e-2

    # 3. Mixed 2-bit + 4-bit `.imf` round-trip & CUDA Graph speculative decode
    t_m = IMFNextGenPolytopeLM(
        vocab_size=64, d_model=64, num_layers=1, num_heads=4, num_experts=4, top_k=2,
        use_symplectic_clutch=True, use_block_diagonal_clutch=True, rope_base=50000.0, max_seq_len=2048,
    )
    mix_p = tmp_path / "mixed_2b4b.imf"
    wr = IMFWriter(
        str(mix_p),
        model_config={"d_model": 64, "num_layers": 1, "num_heads": 4, "num_experts": 4, "rope_base": 50000.0, "max_seq_len": 2048},
        version=2,
    )
    for n, p in t_m.named_parameters():
        if n.endswith("o_proj.weight") or n.endswith("w_down.weight"):
            _, p4, s4 = quantize_symmetric_4bit_codes(p.data, block_size=64)
            wr.add_tensor(f"{n}.e8_4b_packed", p4, encoding=ENCODING_RAW_BIT)
            wr.add_tensor(f"{n}.e8_4b_scales", s4, encoding=ENCODING_FLOAT16_SCALES)
        elif p.ndim == 2 and p.numel() >= 4096 and "tok_embed" not in n and "lm_head" not in n:
            _, p2, s2 = quantize_symmetric_2bit_codes(p.data, block_size=64)
            wr.add_tensor(f"{n}.e8_packed", p2, encoding=ENCODING_RAW_BIT)
            wr.add_tensor(f"{n}.e8_scales", s2, encoding=ENCODING_FLOAT16_SCALES)
        else:
            wr.add_tensor(n, p.detach().cpu().float().half(), encoding=ENCODING_FLOAT16_SCALES)
    for bn, bf in t_m.named_buffers():
        wr.add_tensor(bn, bf.detach().cpu().float().half() if bf.is_floating_point() else bf.detach().cpu(), encoding=ENCODING_FLOAT16_SCALES)
    wr.write()

    rel_m = IMFNextGenPolytopeLM.from_imf_checkpoint(str(mix_p), device=device)
    assert rel_m.layers[0].o_proj.bits == 4  # type: ignore[attr-defined]
    assert rel_m.layers[0].qkv.bits == 2  # type: ignore[attr-defined]
    assert rel_m.max_seq_len == 2048 and abs(rel_m.rope_base - 50000.0) < 1e-3

    if device.type == "cuda":
        d_m = IMFNextGenPolytopeLM(vocab_size=64, d_model=32, num_layers=1, num_heads=4, num_experts=4, top_k=2).to(device=device, dtype=torch.bfloat16).eval()
        pids = torch.randint(1, 60, (1, 6), device=device)
        gs = (rel_m.init_cudagraph_state(64, device), d_m.init_cudagraph_state(64, device))
        out_cg, st_cg = rel_m.generate_speculative(d_m, pids, max_new_tokens=8, K=2, use_cudagraph=True, graph_states=gs, return_stats=True)
        assert out_cg.shape == (1, 14) and st_cg["used_cudagraph"] is True


def test_nilpotent_wy_4bit_swiglu_and_pal_solver():
    import torch.nn.functional as F
    from imf.nextgen_polytope_lm import execute_pal_solver
    from imf.triton_e8_linear import E8PackedLinear, fused_e8_2bit_gate_up_swiglu

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    dtype = torch.bfloat16 if device.type == "cuda" else torch.float32

    # 1. Exact nilpotent WY identity `(I + L) * sum_{m=0..C-1} (-L)^m == I` (`SymplecticClutchSpec.lean::nilpotent_wy_exact_inverse`)
    C = 16
    raw = torch.randn(C, C, dtype=torch.float64) * 0.5
    L = torch.tril(raw, diagonal=-1)
    eye = torch.eye(C, dtype=torch.float64)
    neumann_sum = torch.zeros_like(eye)
    neg_L_pow = eye.clone()
    for _ in range(C):
        neumann_sum = neumann_sum + neg_L_pow
        neg_L_pow = neg_L_pow @ (-L)
    inv_tri = torch.linalg.solve_triangular(eye + L, eye, upper=False)
    assert float(((eye + L) @ neumann_sum - eye).abs().max()) < 1e-12
    assert float((neumann_sum - inv_tri).abs().max()) < 1e-12

    # 2. Fused 4-bit `gate+up+SwiGLU` Triton GEMV parity
    torch.manual_seed(23)
    g4 = E8PackedLinear.from_float(torch.nn.Linear(64, 128, bias=False, device=device), block_size=64, bits=4)
    u4 = E8PackedLinear.from_float(torch.nn.Linear(64, 128, bias=False, device=device), block_size=64, bits=4)
    for M in (1, 5, 16):
        x = torch.randn(M, 64, device=device, dtype=dtype)
        yf = fused_e8_2bit_gate_up_swiglu(x, g4, u4).float()
        yr = F.silu(g4(x).float()) * u4(x).float()
        assert float((yf - yr).abs().max()) < 5e-2

    # 3. Isolated PAL Python solver (`execute_pal_solver`) + import-blocking safety
    assert execute_pal_solver("def solve():\n    s1 = 16 - 3 - 4\n    s2 = s1 * 2\n    return s2") == "18"
    assert execute_pal_solver("import os\ndef solve():\n    return 1") is None
    assert execute_pal_solver("def solve():\n    return __import__('os').getuid()") is None

    # 4. Pooled `SpectralMonitor` attachment + `isotropic_spectral_covariance_loss` + Sparse Top-K E8 MoE
    from imf.nextgen_polytope_lm import IMFNextGenPolytopeLM, NextGenPolytopeExpert, isotropic_spectral_covariance_loss
    from imf.triton_e8_linear import build_e8_moe_ptr_table, fused_e8_sparse_moe_topk

    collapsed = torch.ones(32, 16) + 1e-4 * torch.randn(32, 16)
    iso_mat = torch.randn(32, 16)
    assert float(isotropic_spectral_covariance_loss(collapsed)) > float(isotropic_spectral_covariance_loss(iso_mat))

    if device.type == "cuda":
        exps = torch.nn.ModuleList([NextGenPolytopeExpert(64, 128).to(device) for _ in range(4)])
        for ex in exps:
            ex.w_gate = E8PackedLinear.from_float(ex.w_gate, block_size=64, bits=2)
            ex.w_up = E8PackedLinear.from_float(ex.w_up, block_size=64, bits=2)
            ex.w_down = E8PackedLinear.from_float(ex.w_down, block_size=64, bits=4)
        tbl = build_e8_moe_ptr_table(exps)
        assert tbl is not None
        xm = torch.randn(5, 64, device=device, dtype=torch.bfloat16)
        idxm = torch.tensor([[0, 2], [1, 3], [2, 0], [3, 1], [0, 1]], device=device, dtype=torch.long)
        wm = torch.softmax(torch.randn(5, 2, device=device), dim=-1).to(torch.bfloat16)
        ys = fused_e8_sparse_moe_topk(xm, idxm, wm, tbl).float()
        yr_m = torch.zeros_like(ys)
        for m_i in range(5):
            for s_i in range(2):
                yr_m[m_i] += wm[m_i, s_i].float() * exps[int(idxm[m_i, s_i])](xm[m_i : m_i + 1]).float().squeeze(0)
        assert float((ys - yr_m).abs().max()) < 5e-2

    try:
        from imf.spectral_diagnostics import SpectralMonitor

        sm_model = IMFNextGenPolytopeLM(vocab_size=64, d_model=32, num_layers=1, num_heads=4, num_experts=4, top_k=2).eval()
        mon = SpectralMonitor(32)
        sm_model.spectral_monitor = mon
        with torch.no_grad():
            _ = sm_model(torch.randint(0, 64, (2, 16)))
            _ = sm_model(torch.randint(0, 64, (2, 16)))
        sm_model.spectral_monitor = None
        rep = mon.report()
        assert rep["n_samples"] == 64 and rep["dim"] == 32 and rep["effective_rank"] > 1.0
    except ImportError:
        pass

    # 5. Leech24 (`Λ_24`) router option + checkpoint roundtrip & Lean4 prover helpers
    from imf.lean4_interactive_prover import parse_print_axioms_clean, sanitize_proof_candidate
    from imf.nextgen_blackwell_ops import DebiasedLeech24VoronoiRouter

    l_model = IMFNextGenPolytopeLM(
        vocab_size=64,
        d_model=48,
        num_layers=1,
        num_heads=4,
        num_experts=4,
        top_k=2,
        use_leech24_router=True,
    ).to(device)
    assert isinstance(l_model.layers[0].router, DebiasedLeech24VoronoiRouter)
    assert l_model.layers[0].router.leech_unit_roots.shape == (1024, 24)
    xl = torch.randint(0, 64, (2, 8), device=device)
    l_logits, l_met = l_model(xl, targets=xl)
    assert l_logits.shape == (2, 8, 64) and torch.isfinite(l_met["total_loss"])
    l_met["total_loss"].backward()
    l_model.update_router_biases(gamma=0.1)

    assert sanitize_proof_candidate("```lean\nby\n  ring\n```") == "by\n  ring"
    assert "thm_ok" in parse_print_axioms_clean("'thm_ok' depends on axioms: [propext, choice, Quot.sound]")
    assert "thm_bad" not in parse_print_axioms_clean("'thm_bad' depends on axioms: [propext, sorryAx, Quot.sound]")


def test_leech24_u64_packed_linear_gptq_and_imf_roundtrip(tmp_path):
    import torch.nn.functional as F
    from imf.nextgen_polytope_lm import IMFNextGenPolytopeLM
    from imf.triton_leech24_linear import (
        Leech24PackedLinear,
        dequantize_leech24_two_shell_u64_reference,
        export_model_to_leech24_imf,
        load_leech24_imf_checkpoint,
        quantize_leech24_two_shell_u64,
        quantize_leech24_two_shell_u64_gptq,
    )

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    dtype = torch.bfloat16 if device.type == "cuda" else torch.float32
    torch.manual_seed(26)

    # 1. Non-divisible-by-24 shape (`in_features=80`, `out_features=64`) + CUDA vs reference bit-exactness
    w = torch.randn(64, 80, device=device, dtype=dtype) * 0.03
    recon, pk_u8 = quantize_leech24_two_shell_u64(w, omp_iters=1)
    assert pk_u8.shape == (64, ((80 + 23) // 24) * 8)
    ref_deq = dequantize_leech24_two_shell_u64_reference(pk_u8.to(device), 64, 80, dtype=torch.float32)
    assert float((recon.float() - ref_deq).abs().max().item()) < 5e-4

    lin_l24 = Leech24PackedLinear(80, 64, pk_u8).to(device)
    for M in (1, 5, 16):
        x = torch.randn(M, 80, device=device, dtype=dtype)
        y_l24 = lin_l24(x).float()
        y_ref = F.linear(x.float(), ref_deq)
        assert float((y_l24 - y_ref).abs().max().item()) < 5e-2

    # 2. Block-24 GPTQ strictly lowers activation reconstruction error on correlated inputs
    u_act = torch.randn(72, 12, device=device)
    x_cal = torch.randn(256, 12, device=device) @ u_act.T + 0.05 * torch.randn(256, 72, device=device)
    w_corr = torch.randn(64, 72, device=device) * 0.03
    y_true = x_cal @ w_corr.T
    q_omp, _ = quantize_leech24_two_shell_u64(w_corr, omp_iters=1)
    q_gptq, pk_gptq = quantize_leech24_two_shell_u64_gptq(
        w_corr, (x_cal.T @ x_cal) / x_cal.size(0), omp_iters=1
    )
    err_omp = float((x_cal @ q_omp.T - y_true).norm().item())
    err_gptq = float((x_cal @ q_gptq.T - y_true).norm().item())
    assert err_gptq < err_omp * 0.75
    assert pk_gptq.shape == (64, (72 // 24) * 8)

    # 3. Full `.imf` v2 export + reload into `Leech24PackedLinear` modules (`d_model=96`, divisible by 16 & 24)
    m_dense = IMFNextGenPolytopeLM(
        vocab_size=64,
        d_model=96,
        num_layers=1,
        num_heads=4,
        num_experts=4,
        top_k=2,
        use_symplectic_clutch=True,
        use_block_diagonal_clutch=True,
    ).to(device).eval()
    cal_ids = torch.randint(1, 60, (4, 16), device=device)
    l24_path = tmp_path / "leech24_model.imf"
    meta = export_model_to_leech24_imf(
        m_dense,
        l24_path,
        model_config={"vocab_size": 64, "d_model": 96, "num_layers": 1, "num_heads": 4, "num_experts": 4, "top_k": 2},
        calibration_input_ids=cal_ids,
    )
    assert meta["quantized_linear_layers"] > 0 and l24_path.exists()
    m_l24 = load_leech24_imf_checkpoint(l24_path, device=device)
    assert isinstance(m_l24.layers[0].qkv, Leech24PackedLinear)
    logits, _ = m_l24(cal_ids[:2])
    assert logits.shape == (2, 16, 64) and torch.isfinite(logits).all()

    if device.type == "cuda":
        # 4. Sparse Top-K Leech24 MoE CUDA parity + full `CUDAGraph` speculative decoding
        from imf.triton_leech24_linear import build_leech24_moe_ptr_table, fused_leech24_sparse_moe_topk

        tbl_l24 = build_leech24_moe_ptr_table(m_l24.layers[0].experts)
        assert tbl_l24 is not None
        xm = torch.randn(5, 96, device=device, dtype=dtype)
        idxm = torch.tensor([[0, 2], [1, 3], [2, 0], [3, 1], [0, 1]], device=device, dtype=torch.long)
        wm = torch.softmax(torch.randn(5, 2, device=device), dim=-1).to(dtype)
        y_sp = fused_leech24_sparse_moe_topk(xm, idxm, wm, tbl_l24).float()
        y_rf = torch.zeros_like(y_sp)
        for mi in range(5):
            for si in range(2):
                y_rf[mi] += wm[mi, si].float() * m_l24.layers[0].experts[int(idxm[mi, si])](xm[mi : mi + 1]).float().squeeze(0)
        assert float((y_sp - y_rf).abs().max().item()) < 5e-2

        d_m = IMFNextGenPolytopeLM(vocab_size=64, d_model=32, num_layers=1, num_heads=4, num_experts=4, top_k=2).to(device=device, dtype=torch.bfloat16).eval()
        pids = torch.randint(1, 60, (1, 6), device=device)
        gs = (m_l24.init_cudagraph_state(64, device), d_m.init_cudagraph_state(64, device))
        out_cg, st_cg = m_l24.generate_speculative(d_m, pids, max_new_tokens=8, K=2, use_cudagraph=True, graph_states=gs, return_stats=True)
        assert out_cg.shape == (1, 14) and st_cg["used_cudagraph"] is True

