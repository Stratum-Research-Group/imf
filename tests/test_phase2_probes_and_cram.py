import pytest
import torch

from benchmarks.probes.models import InputDependentCayleyLieSSM, ProbeNet
from benchmarks.probes.tasks import (
    DIR_CHAIN_VOCAB,
    DIR_NODES,
    DIR_PAIR_VOCAB,
    MQAR_PAIR_VOCAB,
    VALS,
    directional_chain_batch,
    directional_mqar_pair_batch,
    overwrite_mqar_pair_batch,
    track_batch,
)
from imf.holographic_entanglement_pipeline import CRAMEquilibriumHead

DEV = "cuda" if torch.cuda.is_available() else "cpu"


def test_cram_equilibrium_head_energy_decrease_and_early_halt():
    torch.manual_seed(0)
    head = CRAMEquilibriumHead(
        d_model=64, num_attractors=32, beta=2.0, step_size=0.35, max_steps=20, eps=1e-4, phantom_grad=True
    ).to(DEV)
    x = torch.randn(4, 12, 64, device=DEV, requires_grad=True)

    # 1. Eval trajectory reduces energy and converges early
    head.eval()
    with torch.no_grad():
        e0 = head.energy(x, x).mean().item()
        z_eq = head(x)
        e_final = head.energy(z_eq, x).mean().item()
    assert e_final <= e0 + 1e-5
    assert 1 <= head.last_steps_taken <= 20

    # 2. Training phantom-gradient backward reaches both x and attractors
    head.train()
    z_tr = head(x)
    z_tr.pow(2).sum().backward()
    assert x.grad is not None and torch.isfinite(x.grad).all()
    assert head.attractors.grad is not None and float(head.attractors.grad.abs().sum().item()) > 0.0


def test_directional_chain_and_pair_tasks_well_formed():
    g = torch.Generator().manual_seed(9)
    xp, yp, rev_p = directional_mqar_pair_batch(16, n_edges=6, gen=g)
    assert xp.shape == (16, 7) and yp.shape == (16,) and rev_p.shape == (16,)
    assert int(xp.max()) < DIR_PAIR_VOCAB and int(yp.max()) < DIR_NODES

    xc, yc, rev_c = directional_chain_batch(16, n_edges=6, gen=g)
    assert xc.shape == (16, 20) and yc.shape == (16,) and rev_c.shape == (16,)
    assert int(xc.max()) < DIR_CHAIN_VOCAB and int(yc.max()) < DIR_NODES


def test_input_dependent_cayley_lie_orthogonality():
    torch.manual_seed(3)
    m = InputDependentCayleyLieSSM(d_model=64, heads=8).to(DEV)
    x = torch.randn(2, 10, 64, device=DEV, requires_grad=True)
    raw_g = m.gen_proj(x).view(2, 10, 8, 8, 8).float()
    A = 0.5 * (raw_g - raw_g.transpose(-1, -2))
    eye = torch.eye(8, device=DEV)
    U = torch.linalg.solve(eye + A, eye - A)
    orth_err = (torch.matmul(U.transpose(-1, -2), U) - eye).abs().max().item()
    assert orth_err < 1e-5

    y = m(x)
    assert y.shape == (2, 10, 64)
    y.sum().backward()
    assert m.gen_proj.weight.grad is not None


@pytest.mark.parametrize("kind", ["savg_dir_dual", "savg_dir_sym", "mh_pt_erase_wy", "mh_pt_erase_gdn2", "mh_pt_erase_cram", "lie_id"])
def test_phase2_probe_kinds_forward_and_backward(kind):
    net = ProbeNet(kind, vocab=MQAR_PAIR_VOCAB, n_classes=VALS, d_model=64, preset="m512").to(DEV)
    x, y, _ = overwrite_mqar_pair_batch(4, n_writes=6, n_distinct_keys=3)
    logits = net(x.to(DEV))
    assert logits.shape == (4, VALS)
    torch.nn.functional.cross_entropy(logits, y.to(DEV)).backward()

    if kind == "lie_id":
        xt, yt = track_batch("s5", 4, 8)
        net_s5 = ProbeNet("lie_id", vocab=4, n_classes=120, d_model=64, preset="m512").to(DEV)
        lg = net_s5(xt.to(DEV), all_positions=True)
        assert lg.shape == (4, 8, 120)
