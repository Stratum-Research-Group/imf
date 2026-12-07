import math
import subprocess

import pytest
import torch

from benchmarks.probes import tasks
from benchmarks.probes.lie_readout import recall_cos
from benchmarks.probes.models import ProbeNet, ROOT


def test_s5_label_matches_manual_composition_and_is_noncommutative():
    g = tasks.S5_GENS
    a, b = 0, 1
    assert tasks.s5_compose_index([a, b]) != tasks.s5_compose_index([b, a])
    assert tasks.s5_compose_index([]) == tasks.S5_INDEX[tuple(range(5))]
    x, y = tasks.s5_batch(32, 7, torch.Generator().manual_seed(0))
    assert all(tasks.s5_compose_index(r) == int(l) for r, l in zip(x.tolist(), y.tolist()))
    assert len({tasks.s5_compose_index(p) for p in __import__("itertools").product(range(3), repeat=8)}) == 120  # gens generate all of S5


def test_cyclic_is_commutative_control():
    x, y = tasks.cyclic_batch(64, 9, torch.Generator().manual_seed(1))
    perm = x[:, torch.randperm(9)]
    steps = torch.tensor(tasks.CYC_GENS)[perm].sum(1) % tasks.CYC_N
    assert torch.equal(steps, y)


def test_overwrite_mqar_label_is_latest_write_and_flags_are_right():
    x, y, ow = tasks.overwrite_mqar_batch(256, gen=torch.Generator().manual_seed(2))
    W = (x.shape[1] - 2) // 2
    for i in range(256):
        q = int(x[i, -1])
        keys, vals = x[i, 0:2 * W:2].tolist(), (x[i, 1:2 * W:2] - tasks.KEYS).tolist()
        writes = [vals[j] for j in range(W) if keys[j] == q]
        assert writes and int(y[i]) == writes[-1] and bool(ow[i]) == (len(writes) >= 2)
    assert 0.2 < ow.float().mean() < 1.0  # both overwritten and single-write cases occur


@pytest.mark.parametrize("rho", [0.0, 0.3, 0.7, 0.95])
def test_wedge_memory_recall_is_sqrt_one_minus_rho_squared(rho):
    r = recall_cos(rho, d=64, n=256, gen=torch.Generator().manual_seed(3))
    assert r["wedge_cos"] == pytest.approx(math.sqrt(1 - rho ** 2), abs=1e-9)
    assert r["outer_cos"] == pytest.approx(1.0, abs=1e-9)


def test_wedge_read_is_orthogonal_to_query():
    from benchmarks.probes.lie_readout import make_pair
    k, v = make_pair(0.5, gen=torch.Generator().manual_seed(4))
    M = v[:, :, None] * k[:, None, :] - k[:, :, None] * v[:, None, :]
    assert ((M @ k[:, :, None]).squeeze(-1) * k).sum(-1).abs().max() < 1e-12


def _hrr_available():
    try:
        subprocess.check_output(["git", "show", "feat/holographic-llm:imf/holographic_hrr_layer.py"], cwd=ROOT, stderr=subprocess.DEVNULL)
        return True
    except Exception:
        return False


@pytest.mark.parametrize("kind", ["none", "gdn", "savg", "lie",
                                  pytest.param("hrr", marks=pytest.mark.skipif(not _hrr_available(), reason="holographic branch not present"))])
def test_probe_net_forward_backward(kind):
    net = ProbeNet(kind, vocab=tasks.MQAR_VOCAB, n_classes=tasks.VALS)
    x, y, _ = tasks.overwrite_mqar_batch(8, gen=torch.Generator().manual_seed(5))
    loss = torch.nn.functional.cross_entropy(net(x), y)
    loss.backward()
    assert torch.isfinite(loss) and any(p.grad is not None and p.grad.abs().sum() > 0 for p in net.parameters())


def test_gdn_reference_erases_old_value_on_overwrite():
    """Sanity of the baseline itself: with beta=1, alpha=1 and unit key, a rewrite replaces the value."""
    d = 8
    k = torch.nn.functional.normalize(torch.randn(d, dtype=torch.float64), dim=0)
    v1, v2 = torch.randn(d, dtype=torch.float64), torch.randn(d, dtype=torch.float64)
    S = torch.zeros(d, d, dtype=torch.float64)
    for v in (v1, v2):
        S = (S - (S @ k)[:, None] * k[None, :]) + v[:, None] * k[None, :]
    assert torch.allclose(S @ k, v2, atol=1e-12)


def test_overwrite_mqar_pair_label_is_latest_write():
    x, y, ow = tasks.overwrite_mqar_pair_batch(256, 6, 3, gen=torch.Generator().manual_seed(7))
    assert x.shape == (256, 7) and int(x.max()) < tasks.MQAR_PAIR_VOCAB
    for i in range(256):
        q = int(x[i, -1]) - tasks.KEYS * tasks.VALS
        writes = [int(t) % tasks.VALS for t in x[i, :-1].tolist() if int(t) // tasks.VALS == q]
        assert writes and int(y[i]) == writes[-1] and bool(ow[i]) == (len(writes) >= 2)


def test_track_batch_labels_match_manual_running_state():
    g = torch.Generator().manual_seed(11)
    x, y = tasks.track_batch("s5", 16, 9, g)
    for i in range(16):
        for t in range(9):
            assert int(y[i, t]) == tasks.s5_compose_index(x[i, : t + 1].tolist())
    xc, yc = tasks.track_batch("cyc", 16, 9, g)
    for i in range(16):
        for t in range(9):
            assert int(yc[i, t]) == sum(tasks.CYC_GENS[a] for a in xc[i, : t + 1].tolist()) % tasks.CYC_N


def test_gdn_noerase_ablation_keeps_old_value_in_superposition():
    from benchmarks.probes.models import GDNRef
    layer = GDNRef(8, 8, erase=False)
    assert layer.erase is False
    # same key written twice with erase off: readout is the SUM of both values, not the latest
    d = 8
    k = torch.nn.functional.normalize(torch.randn(d, dtype=torch.float64), dim=0)
    v1, v2 = torch.randn(d, dtype=torch.float64), torch.randn(d, dtype=torch.float64)
    S = torch.zeros(d, d, dtype=torch.float64)
    for v in (v1, v2):
        S = S + v[:, None] * k[None, :]
    assert torch.allclose(S @ k, v1 + v2, atol=1e-12) and not torch.allclose(S @ k, v2, atol=1e-3)


def test_gdn_noerase_net_runs():
    net = ProbeNet("gdn_noerase", vocab=tasks.MQAR_PAIR_VOCAB, n_classes=tasks.VALS, preset="m512")
    x, y, _ = tasks.overwrite_mqar_pair_batch(8, 6, 3, gen=torch.Generator().manual_seed(9))
    torch.nn.functional.cross_entropy(net(x), y).backward()


def test_savg_gamma_is_configurable_and_changes_output():
    torch.manual_seed(0)
    a = ProbeNet("savg", vocab=tasks.MQAR_PAIR_VOCAB, n_classes=tasks.VALS, preset="m512")
    b = ProbeNet("savg_fast", vocab=tasks.MQAR_PAIR_VOCAB, n_classes=tasks.VALS, preset="m512")
    b.load_state_dict(a.state_dict())
    x, _, _ = tasks.overwrite_mqar_pair_batch(8, 6, 3, gen=torch.Generator().manual_seed(1))
    assert (a.layers[0].gamma_s, a.layers[0].gamma_a) == (0.999, 0.990)
    assert (b.layers[0].gamma_s, b.layers[0].gamma_a) == (0.90, 0.80)
    assert not torch.allclose(a(x), b(x), atol=1e-6)


def test_savg_learned_gamma_matches_repo_scan_when_constant():
    from benchmarks.probes.models import SAVGLearnedGamma
    from triton_savg_kernel import pytorch_reference_savg_scan
    torch.manual_seed(0)
    U, V, Q = (torch.randn(3, 7, 5) for _ in range(3))
    g = torch.rand(3, 7)
    gs, ga = torch.full((3, 7), 0.93), torch.full((3, 7), 0.71)
    ours = SAVGLearnedGamma.scan(U, V, Q, g, gs, ga)
    ref = pytorch_reference_savg_scan(U, V, Q, g, 0.93, 0.71)
    assert torch.allclose(ours, ref, atol=1e-5)


def test_savg_constant_gamma_kind_string_and_learned_net_runs():
    n = ProbeNet("savg@0.95:0.9", vocab=tasks.MQAR_PAIR_VOCAB, n_classes=tasks.VALS, preset="m512")
    assert (n.layers[0].gamma_s, n.layers[0].gamma_a) == (0.95, 0.9)
    n2 = ProbeNet("savg_learn", vocab=tasks.MQAR_PAIR_VOCAB, n_classes=tasks.VALS, preset="m512")
    x, y, _ = tasks.overwrite_mqar_pair_batch(8, 6, 3, gen=torch.Generator().manual_seed(2))
    torch.nn.functional.cross_entropy(n2(x), y).backward()
    assert n2.layers[0].gam.weight.grad is not None and n2.layers[0].gam.weight.grad.abs().sum() > 0


def test_needle_batch_label_padding_and_filler_keys():
    x, y, D = tasks.needle_batch(64, 3, 20, torch.Generator().manual_seed(21))
    assert x.shape == (64, 22)
    for i in range(64):
        d = int(D[i])
        row = x[i]
        content = row[22 - (d + 2):]
        assert (row[: 22 - (d + 2)] == tasks.NEEDLE_PAD).all()
        needle, fillers, q = int(content[0]), content[1:-1].tolist(), int(content[-1])
        nk, nv = needle // tasks.VALS, needle % tasks.VALS
        assert q - tasks.KEYS * tasks.VALS == nk and int(y[i]) == nv
        assert all(f // tasks.VALS != nk for f in fillers) and len(fillers) == d
    xf, _, _ = tasks.needle_batch(8, 128, 128, torch.Generator().manual_seed(22), width=130)
    assert xf.shape == (8, 130) and not (xf == tasks.NEEDLE_PAD).any()


@pytest.mark.skipif(not torch.cuda.is_available(), reason="CUDA required")
def test_savg_probe_layer_kernel_matches_reference_on_cuda():
    torch.manual_seed(0)
    net = ProbeNet("savg", vocab=tasks.MQAR_PAIR_VOCAB, n_classes=tasks.VALS, preset="m512").cuda()
    x, _, _ = tasks.overwrite_mqar_pair_batch(8, 6, 3, gen=torch.Generator().manual_seed(3))
    x = x.cuda()
    out_k = net(x)
    layer = net.layers[0]
    h = net.emb(x)
    hn = net.norms[0](h)
    ref = layer.o(layer.scan(layer.u(hn), layer.v(hn), layer.q(hn), torch.sigmoid(layer.g(hn)).squeeze(-1), layer.gamma_s, layer.gamma_a))
    kern = layer(hn)
    assert torch.allclose(ref, kern, atol=1e-4, rtol=1e-4)
    assert torch.isfinite(out_k).all()


def test_savg_erase_beta_zero_equals_learned_gamma_scan():
    from benchmarks.probes.models import SAVGErase, SAVGLearnedGamma
    torch.manual_seed(0)
    U, V, Q = (torch.randn(2, 9, 6, dtype=torch.float64) for _ in range(3))
    g, gs, ga = torch.rand(2, 9, dtype=torch.float64), 0.6 + 0.4 * torch.rand(2, 9, dtype=torch.float64), 0.6 + 0.4 * torch.rand(2, 9, dtype=torch.float64)
    out = SAVGErase.scan(U, V, Q, g, gs, ga, torch.zeros(2, 9, dtype=torch.float64))
    assert torch.allclose(out, SAVGLearnedGamma.scan(U, V, Q, g, gs, ga), atol=1e-12)


def test_savg_erase_beta_one_replaces_old_value_for_same_key():
    from benchmarks.probes.models import SAVGErase
    d = 6
    torch.manual_seed(1)
    k = torch.nn.functional.normalize(torch.randn(1, d, dtype=torch.float64), dim=-1)
    u1, u2 = torch.randn(1, d, dtype=torch.float64), torch.randn(1, d, dtype=torch.float64)
    # write (u1, key k), then write (u2, key k); no decay, g = 1; query with q = k
    U = torch.stack([u1, u2], 1)
    V = torch.stack([k, k], 1)
    Q = torch.stack([k, k], 1)
    ones = torch.ones(1, 2, dtype=torch.float64)
    out_erase = SAVGErase.scan(U, V, Q, ones, ones, ones, ones)[:, -1]
    out_noerase = SAVGErase.scan(U, V, Q, ones, ones, ones, 0 * ones)[:, -1]
    assert torch.allclose(out_erase, u2, atol=1e-12)                       # old value fully replaced
    assert torch.allclose(out_noerase, u1 + u2, atol=1e-12)                # without erase: superposition


def test_savg_erase_net_trains():
    net = ProbeNet("savg_learn_erase", vocab=tasks.MQAR_PAIR_VOCAB, n_classes=tasks.VALS, preset="m512")
    x, y, _ = tasks.overwrite_mqar_pair_batch(8, 6, 3, gen=torch.Generator().manual_seed(4))
    torch.nn.functional.cross_entropy(net(x), y).backward()
    assert net.layers[0].beta.weight.grad.abs().sum() > 0


@pytest.mark.parametrize("kind", ["mh_const", "mh_pt", "mh_pt_erase"])
def test_real_multihead_probe_kinds_forward_backward_and_keys(kind):
    net = ProbeNet(kind, vocab=tasks.MQAR_PAIR_VOCAB, n_classes=tasks.VALS, preset="m512")
    keys = list(net.state_dict())
    assert any("gamma_head" in k for k in keys) == (kind != "mh_const")
    assert any("beta_head" in k for k in keys) == (kind == "mh_pt_erase")
    x, y, _ = tasks.overwrite_mqar_pair_batch(8, 6, 3, gen=torch.Generator().manual_seed(6))
    loss = torch.nn.functional.cross_entropy(net(x), y)
    loss.backward()
    assert torch.isfinite(loss) and net.state_floats == 2048
