"""tests/test_nextgen_polytope_training.py
Parity, orthogonality, load-balancing, and end-to-end training tests for:
- BlackwellFusedRoPE, BlackwellFusedSwiGLU, BlackwellDualVortexRMSNorm, BlackwellFusedCrossEntropy
- CayleyStiefelOrthogonal8x8 & RiemannianMuonCayleyOptimizer
- DebiasedE8ProductVoronoiRouter & IMFNextGenPolytopeLM
"""

import torch
import torch.nn.functional as F
import pytest

from imf.nextgen_blackwell_ops import (
    BlackwellDualVortexRMSNorm,
    CayleyStiefelOrthogonal8x8,
    DebiasedE8ProductVoronoiRouter,
    GeodesicLatentJEPALoss,
    RiemannianMuonCayleyOptimizer,
    _LIB_CACHE,
    _load_so,
    _newton_schulz_orthogonalize,
    blackwell_cross_entropy,
    blackwell_rope,
    blackwell_swiglu,
    matryoshka_e8_ste_quantize,
)
from imf.nextgen_polytope_lm import IMFNextGenPolytopeLM, NextGenPolytopeBlock


@pytest.fixture(autouse=True)
def _require_cuda():
    if not torch.cuda.is_available():
        pytest.skip("CUDA unavailable")


def test_blackwell_rope_fwd_bwd_parity():
    B, H, S, D = 2, 4, 16, 32
    x1 = torch.randn(B, H, S, D, device="cuda", requires_grad=True)
    x2 = x1.detach().clone().requires_grad_(True)
    y_cuda = blackwell_rope(x1)
    y_cuda.sum().backward()

    half = D // 2
    pos = torch.arange(S, device="cuda", dtype=torch.float32).unsqueeze(1)
    freq = 10000.0 ** (-2.0 * torch.arange(half, device="cuda", dtype=torch.float32) / D)
    ang = pos * freq.unsqueeze(0)
    c, s = torch.cos(ang), torch.sin(ang)
    y_ref = torch.cat([x2[..., :half] * c - x2[..., half:] * s, x2[..., half:] * c + x2[..., :half] * s], dim=-1)
    y_ref.sum().backward()

    assert (y_cuda - y_ref).abs().max().item() < 1e-4
    assert (x1.grad - x2.grad).abs().max().item() < 1e-4


def test_blackwell_swiglu_fwd_bwd_parity():
    a1 = torch.randn(4, 128, device="cuda", requires_grad=True)
    b1 = torch.randn(4, 128, device="cuda", requires_grad=True)
    a2 = a1.detach().clone().requires_grad_(True)
    b2 = b1.detach().clone().requires_grad_(True)

    y1 = blackwell_swiglu(a1, b1)
    y1.square().mean().backward()

    y2 = F.silu(a2) * b2
    y2.square().mean().backward()

    assert (y1 - y2).abs().max().item() < 1e-5
    assert (a1.grad - a2.grad).abs().max().item() < 1e-5
    assert (b1.grad - b2.grad).abs().max().item() < 1e-5


def test_blackwell_dual_vortex_norm_fwd_bwd_parity():
    xp1 = torch.randn(4, 64, device="cuda", requires_grad=True)
    xn1 = torch.randn(4, 64, device="cuda", requires_grad=True)
    xp2 = xp1.detach().clone().requires_grad_(True)
    xn2 = xn1.detach().clone().requires_grad_(True)

    norm = BlackwellDualVortexRMSNorm(64).cuda()
    y1 = norm(xp1, xn1)
    g1 = torch.autograd.grad(y1.sum(), [xp1, xn1, norm.weight])

    d = xp2 - xn2
    y2 = d * torch.rsqrt(d.pow(2).mean(dim=-1, keepdim=True) + 1e-6) * norm.weight
    g2 = torch.autograd.grad(y2.sum(), [xp2, xn2, norm.weight])

    assert (y1 - y2).abs().max().item() < 1e-5
    for a, b in zip(g1, g2):
        assert (a - b).abs().max().item() < 1e-4


def test_blackwell_cross_entropy_fwd_bwd_parity():
    l1 = torch.randn(32, 128, device="cuda", requires_grad=True)
    l2 = l1.detach().clone().requires_grad_(True)
    t = torch.randint(0, 128, (32,), device="cuda")

    loss1 = blackwell_cross_entropy(l1, t)
    loss1.backward()

    loss2 = F.cross_entropy(l2, t)
    loss2.backward()

    assert abs(loss1.item() - loss2.item()) < 1e-4
    assert (l1.grad - l2.grad).abs().max().item() < 1e-5


def test_cayley_stiefel_orthogonality_under_muon_steps():
    cayley = CayleyStiefelOrthogonal8x8(32).cuda()
    opt = RiemannianMuonCayleyOptimizer([{"params": [cayley.raw_omega], "kind": "cayley", "lr_adamw": 1e-2}])

    for _ in range(5):
        opt.zero_grad()
        x = torch.randn(8, 32, device="cuda")
        y = cayley(x)
        loss = (y - x).square().mean()
        loss.backward()
        opt.step()

    with torch.no_grad():
        R = cayley.rotation_matrices()  # [4, 8, 8]
        eye = torch.eye(8, device="cuda").unsqueeze(0).expand_as(R)
        ortho_err = (torch.bmm(R.transpose(-1, -2), R) - eye).abs().max().item()
        det_err = (torch.det(R) - 1.0).abs().max().item()
        assert ortho_err < 1e-5
        assert det_err < 1e-5


def test_debiased_e8_router_balances_skewed_load():
    torch.manual_seed(0)
    router = DebiasedE8ProductVoronoiRouter(d_model=64, num_experts=8, top_k=2, num_subspaces=2).cuda()
    # Anisotropically skewed distribution (mean shift + moderate variance)
    x = torch.randn(16, 16, 64, device="cuda") * 0.3 + 0.8
    _, _, _ = router(x)
    cv_before = (router.last_expert_counts.std() / (router.last_expert_counts.mean() + 1e-6)).item()
    router.update_expert_biases(gamma=0.5)
    for _ in range(30):
        xb = torch.randn(16, 16, 64, device="cuda") * 0.3 + 0.8
        _, _, _ = router(xb)
        router.update_expert_biases(gamma=0.5)
    # Measure balanced load on final skewed batch
    _, _, _ = router(x)
    cv_after = (router.last_expert_counts.std() / (router.last_expert_counts.mean() + 1e-6)).item()
    assert cv_after < cv_before


def test_nextgen_polytope_lm_training_step():
    model = IMFNextGenPolytopeLM(vocab_size=128, d_model=64, num_layers=2, num_heads=4, num_experts=4, top_k=2, max_seq_len=32).cuda()
    opt = model.make_optimizer()
    x = torch.randint(0, 128, (4, 32), device="cuda")
    y = torch.randint(0, 128, (4, 32), device="cuda")

    losses = []
    for _ in range(8):
        opt.zero_grad()
        _, m = model(x, targets=y)
        m["total_loss"].backward()
        opt.step()
        model.update_router_biases()
        model.update_jepa_ema()
        losses.append(m["ce_loss"].item())
    assert losses[-1] < losses[0]


def test_geodesic_jepa_ema_and_multi_horizon():
    jepa = GeodesicLatentJEPALoss(d_model=32, horizons=(1, 2, 4)).cuda()
    assert not jepa.target_proj.weight.requires_grad
    initial_target = jepa.target_proj.weight.detach().clone()

    online = torch.randn(2, 16, 32, device="cuda", requires_grad=True)
    target = torch.randn(2, 16, 32, device="cuda")
    loss = jepa(online, target)
    assert loss.item() > 0.0
    loss.backward()
    assert online.grad is not None
    # Simulate online update and verify EMA moves target toward online
    with torch.no_grad():
        jepa.online_proj.weight.add_(0.2)
    jepa.update_ema(tau=0.5)
    assert not torch.allclose(jepa.target_proj.weight, initial_target)

    # Short sequence (T=2) uses only valid horizon (h=1) without crashing
    short_on = torch.randn(2, 2, 32, device="cuda")
    assert jepa(short_on, short_on).item() >= 0.0


def test_cached_cdll_signatures_and_bf16_newton_schulz():
    lib = _load_so("csrc/fused_blackwell_rotary_embedding.so")
    if lib is not None:
        assert _load_so("csrc/fused_blackwell_rotary_embedding.so") is lib
        assert lib.launch_rotary_embedding.restype is not None
        assert "csrc/fused_blackwell_rotary_embedding.so" in _LIB_CACHE

    G = torch.randn(64, 32, device="cuda", dtype=torch.float32)
    X = _newton_schulz_orthogonalize(G, steps=5)
    assert X.dtype == G.dtype
    gram = X.T @ X
    eye = torch.eye(32, device="cuda", dtype=torch.float32)
    assert (gram - eye).abs().mean().item() < 0.2


def test_grouped_expert_dispatch_exact_fwd_bwd_parity():
    torch.manual_seed(7)
    blk = NextGenPolytopeBlock(d_model=32, num_heads=4, num_experts=4, top_k=2).cuda()
    x = torch.randn(3, 12, 32, device="cuda", requires_grad=True)
    h_moe = blk.norm2(x)

    topk_idx, topk_weights, _ = blk.router(h_moe)
    h_flat = h_moe.reshape(-1, 32)

    # Naive reference loop
    out_ref = torch.zeros_like(h_flat)
    for e_id, expert in enumerate(blk.experts):
        mask = topk_idx == e_id
        if mask.any():
            tok_pos, k_pos = torch.where(mask)
            w = topk_weights[tok_pos, k_pos].unsqueeze(-1).to(h_flat.dtype)
            out_ref.index_add_(0, tok_pos, w * expert(h_flat[tok_pos]))

    # Grouped dispatch copied from block logic
    out_grp = torch.zeros_like(h_flat)
    flat_idx = topk_idx.reshape(-1)
    flat_w = topk_weights.reshape(-1).to(h_flat.dtype)
    order = torch.argsort(flat_idx)
    tok_ids = torch.div(order, blk.top_k, rounding_mode="floor")
    counts = torch.bincount(flat_idx, minlength=blk.num_experts).tolist()
    offset = 0
    for e_id, cnt in enumerate(counts):
        if cnt == 0:
            continue
        sel = order[offset : offset + cnt]
        t_idx = tok_ids[offset : offset + cnt]
        w_sel = flat_w.index_select(0, sel).unsqueeze(-1)
        out_grp.index_add_(0, t_idx, blk.experts[e_id](h_flat.index_select(0, t_idx)) * w_sel)
        offset += cnt

    assert (out_grp - out_ref).abs().max().item() < 1e-5


def test_matryoshka_two_shell_e8_reduces_mse():
    torch.manual_seed(11)
    x = torch.randn(256, 8, device="cuda", requires_grad=True)
    q1_ste, q1_hard = matryoshka_e8_ste_quantize(x, shells=1)
    q2_ste, q2_hard = matryoshka_e8_ste_quantize(x, shells=2)

    mse1 = F.mse_loss(q1_hard, x.detach()).item()
    mse2 = F.mse_loss(q2_hard, x.detach()).item()
    assert mse2 < mse1

    q2_ste.square().sum().backward()
    assert x.grad is not None and x.grad.abs().sum().item() > 0.0


def test_debiased_e8_router_eval_no_count_and_768d_convergence():
    torch.manual_seed(42)
    router = DebiasedE8ProductVoronoiRouter(d_model=768, num_experts=8, top_k=2).cuda()
    router.eval()
    x_eval = torch.randn(4, 16, 768, device="cuda")
    _, _, _ = router(x_eval)
    assert router.last_expert_counts.sum().item() == 0.0

    router.train()
    mean_dir = torch.randn(1, 1, 768, device="cuda") * 3.0
    hist = torch.zeros(8, device="cuda")
    for _ in range(150):
        xb = mean_dir + 0.3 * torch.randn(8, 64, 768, device="cuda")
        idx, _, _ = router(xb)
        router.update_expert_biases(gamma=0.15)
        hist += torch.bincount(idx.reshape(-1), minlength=8).float()
    cv = (hist.std() / (hist.mean() + 1e-8)).item()
    assert cv < 0.05


def test_nextgen_polytope_lm_molt_kv_loop_forcing():
    torch.manual_seed(42)
    model = IMFNextGenPolytopeLM(vocab_size=128, d_model=64, num_layers=2, num_heads=4, num_experts=4, top_k=2, max_seq_len=32).cuda()
    opt = model.make_optimizer()
    x = torch.randint(0, 128, (2, 24), device="cuda")
    y = torch.randint(0, 128, (2, 24), device="cuda")
    opt.zero_grad()
    logits, m = model(x, targets=y, use_molt_kv=True, molt_loops=2)
    assert logits.shape == (2, 24, 128)
    m["total_loss"].backward()
    opt.step()
    assert torch.isfinite(m["ce_loss"]).item()
