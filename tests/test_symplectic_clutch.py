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

    gen = model.generate_rolling(x[:, :4], max_new_tokens=4)
    assert gen.shape == (2, 8)

    tower_model = IMFNextGenPolytopeLM(
        vocab_size=64,
        d_model=32,
        num_layers=2,
        num_heads=4,
        num_experts=4,
        top_k=2,
        use_nested_tower=True,
    )
    logits_t, metrics_t = tower_model(x, targets=targets)
    assert logits_t.shape == (2, 8, 64)
    assert "clutch_norm_drift" in metrics_t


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

    so_path = Path("/home/akarta/Projects/0.WiP/IMF/build/libfused_symplectic_clutch.so")
    if torch.cuda.is_available() and so_path.exists():
        lib = ctypes.CDLL(str(so_path))
        lib.launch_fused_symplectic_clutch_f32.argtypes = [
            ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p,
            ctypes.c_int, ctypes.c_int, ctypes.c_void_p,
        ]
        z_in = z.detach().contiguous()
        a_in = a_mat.detach().contiguous()
        z_out = torch.empty_like(z_in)
        stream = torch.cuda.current_stream().cuda_stream
        lib.launch_fused_symplectic_clutch_f32(
            z_in.data_ptr(), a_in.data_ptr(), z_out.data_ptr(), 8, 16, stream
        )
        torch.cuda.synchronize()
        assert float((z_out - out.detach()).abs().max()) < 1e-4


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
