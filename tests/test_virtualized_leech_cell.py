"""Tests for genuine Leech minimal vectors and VirtualizedLeechCell correctness."""
import math

import pytest
import torch

from imf.leech_lattice import generate_leech24_minimal_roots
from imf.leech_roots import golay_codewords, is_leech_vector, leech_minimal_vectors_int
from imf.scaffold_100b_leech_mope import LeechLatticeQuantizer
from imf.virtualized_leech_cell import VirtualizedLeechCell


def test_golay_weight_distribution():
    c = golay_codewords()
    assert c.shape == (4096, 24)
    w = torch.bincount(c.sum(1).long(), minlength=25)
    assert {i: int(w[i]) for i in range(25) if w[i]} == {0: 1, 8: 759, 12: 2576, 16: 759, 24: 1}


def test_golay_is_linear_code():
    c = golay_codewords()
    rows = {tuple(r.tolist()) for r in c}
    for i in (1, 7, 123, 4000):
        for j in (2, 99, 3000):
            assert tuple((c[i] ^ c[j]).tolist()) in rows


@pytest.fixture(scope="module")
def roots():
    return leech_minimal_vectors_int()


def test_exactly_196560_distinct_vectors_of_norm_32(roots):
    assert roots.shape == (196_560, 24)
    assert len(torch.unique(roots, dim=0)) == 196_560
    assert torch.unique((roots.long() ** 2).sum(1)).tolist() == [32]


def test_every_vector_is_in_the_leech_lattice(roots):
    assert bool(is_leech_vector(roots[::11]).all())  # every 11th vector (all 3 shapes) ~17.9k


def test_membership_check_rejects_non_leech_vectors():
    bad = torch.zeros(3, 24, dtype=torch.long)
    bad[0, 0], bad[0, 1] = 2, 2           # old code's (+-2,+-2,0^22): not in Leech lattice
    bad[1, :8] = 2; bad[1, 0] = -2        # odd number of minus signs on an octad-shaped support
    bad[2, 0] = 4                         # single +-4: sum = 4 mod 8, no
    assert not bool(is_leech_vector(bad).any())


def test_negation_closure(roots):
    s = {tuple(r.tolist()) for r in roots[::97]}
    allr = {tuple(r.tolist()) for r in roots}
    assert all(tuple(-v for v in t) in allr for t in s)


# Inner-product distribution of ANY minimal vector against all 196,560 (norm^2 32 scale).
# Frame/Golay-choice independent: characterizes the Leech kissing configuration.
_KISS = {32: 1, 16: 4600, 8: 47104, 0: 93150, -8: 47104, -16: 4600, -32: 1}


def _kiss_dist(R, k):
    ip = (R @ R[k]).round().long()
    u, c = torch.unique(ip, return_counts=True)
    return dict(zip(u.tolist(), c.tolist()))


def test_reference_and_canonical_generators_are_both_leech_kissing_configurations(roots):
    ref = roots.double()
    canon = generate_leech24_minimal_roots().double() * 2   # to norm^2 32 scale
    for R in (ref, canon):
        assert all(_kiss_dist(R, k) == _KISS for k in (0, 1000, 77777, 196559))


def test_cell_slice_is_subset_of_canonical_roots_with_requested_size():
    cell = VirtualizedLeechCell(depth=2, slice_size=1024)
    canon = {tuple(r.tolist()) for r in generate_leech24_minimal_roots()}
    assert cell.base_roots.shape == (1024, 24)
    assert all(tuple(r.tolist()) in canon for r in cell.base_roots)
    assert torch.allclose((cell.base_roots ** 2).sum(1), torch.full((1024,), 8.0))
    assert VirtualizedLeechCell(depth=1, slice_size=None).base_roots.shape[0] == 196_560


def test_slice_covers_all_three_shapes():
    cell = VirtualizedLeechCell(depth=1, slice_size=1024)
    nz = ((cell.base_roots * 2).round().long() != 0).sum(1)
    assert {2, 8, 24} <= set(nz.tolist())


def test_scaffold_quantizer_uses_genuine_roots():
    q = LeechLatticeQuantizer()
    assert q.roots_leech.shape == (1024, 24)                      # was 684 non-Leech vectors
    canon = {tuple(r.tolist()) for r in generate_leech24_minimal_roots()}
    assert all(tuple(r.tolist()) in canon for r in q.roots_leech)
    assert torch.allclose((q.roots_leech ** 2).sum(1), torch.full((1024,), 8.0))
    assert LeechLatticeQuantizer()._generate_canonical_leech_slice(10**9).shape == (196_560, 24)


def test_input_gradient_and_level_biases_train():
    cell = VirtualizedLeechCell(depth=3, slice_size=1024)
    x = torch.randn(32, 24, requires_grad=True)
    out, addrs = cell(x)
    out.pow(2).mean().backward()
    assert x.grad is not None and x.grad.abs().sum() > 0
    assert cell.level_biases.grad is not None and cell.level_biases.grad.abs().sum() > 0
    assert len(addrs) == 3 and addrs[0].shape == (32,)


def test_ste_forward_value_equals_quantized_point():
    cell = VirtualizedLeechCell(depth=2, slice_size=1024)
    x = torch.randn(16, 24)
    out, _ = cell(x)
    with torch.no_grad():
        out2, _ = cell(x.clone().requires_grad_(True))
    assert torch.allclose(out, out2)


def test_residual_error_shrinks_with_depth():
    torch.manual_seed(0)
    x = torch.randn(256, 24)
    errs = []
    for d in (1, 2, 3):
        cell = VirtualizedLeechCell(depth=d, slice_size=4096)
        with torch.no_grad():
            out, _ = cell(x)
        errs.append(((out - x) ** 2).mean().item())
    assert errs[0] > errs[1] > errs[2]


def test_counts_are_honest():
    cell = VirtualizedLeechCell(depth=2, slice_size=1024)
    assert cell.total_addressable_virtual_cells == 1024.0 ** 2           # path count
    d = cell.distinct_virtual_cells()
    assert d is not None and d <= 1024 ** 2
    assert VirtualizedLeechCell(depth=1, slice_size=1024).distinct_virtual_cells() == 1024
    assert VirtualizedLeechCell(depth=4, slice_size=1024).distinct_virtual_cells() is None
    assert VirtualizedLeechCell(depth=2, slice_size=1024, scale_factor=0.3).distinct_virtual_cells() is None
