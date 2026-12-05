"""Correctness tests for NestedHypercubeCell routing and VirtualizedPolytopeCell autograd/counting."""
import torch
import torch.nn.functional as F

from imf.nested_hypercube_cell import NestedHypercubeCell
from imf.virtualized_polytope_cell import VirtualizedPolytopeCell


# ---------------- NestedHypercubeCell ----------------

def _cell(m=3, depth=2, d=48):
    torch.manual_seed(0)
    return NestedHypercubeCell(d_model=d, hypercube_dim=m, recursion_depth=depth)


def test_routing_weights_depend_on_input_and_are_a_simplex():
    cell = _cell()
    x = torch.randn(4, 6, 48)
    coords = torch.tanh(cell.depth_projections[0](x))
    w = cell.facet_weights(coords)
    assert w.shape == (4, 6, cell.n_facets)
    assert torch.allclose(w.sum(-1), torch.ones(4, 6), atol=1e-6)
    assert (w.max(-1).values - w.min(-1).values).min() > 1e-3  # NOT uniform


def test_factorized_weights_equal_softmax_over_sign_vertices():
    cell = _cell(m=4)
    coords = torch.tanh(torch.randn(5, 7, 4))
    bits = torch.arange(cell.n_facets)
    verts = ((bits[:, None] >> torch.arange(4)) & 1).float() * 2 - 1  # [2^m, m] in {-1,+1}
    ref = F.softmax(coords @ verts.T, dim=-1)
    assert torch.allclose(cell.facet_weights(coords), ref, atol=1e-6)


def test_output_changes_with_input_direction_beyond_residual():
    cell = _cell()
    x = torch.randn(2, 5, 48)
    delta = torch.randn_like(x)
    out_a, out_b = cell(x), cell(x + 0.5 * delta)
    # With input-independent routing, out - x passes through LayerNorm of (x + const);
    # check that the routed content itself varies: compare nested content directly.
    assert not torch.allclose(cell.nested_content(x), cell.nested_content(x + 0.5 * delta), atol=1e-5)
    assert out_a.shape == out_b.shape == x.shape


def test_depth_projections_receive_nonzero_gradient():
    cell = _cell()
    x = torch.randn(3, 8, 48, requires_grad=True)
    (cell(x) * torch.randn(3, 8, 48)).sum().backward()
    for p in cell.depth_projections:
        assert p.weight.grad.abs().max().item() > 1e-6


# ---------------- VirtualizedPolytopeCell ----------------

def test_input_receives_ste_gradient_and_value_unchanged():
    cell = VirtualizedPolytopeCell(depth=3)
    x = torch.randn(32, 8, requires_grad=True)
    out, _ = cell(x)
    out.pow(2).mean().backward()
    assert x.grad is not None and x.grad.abs().sum() > 0
    assert cell.level_biases.grad is not None
    # STE must not alter the forward value
    with torch.no_grad():
        out2, _ = cell(x.detach())
    assert torch.allclose(out, out2, atol=1e-6)


def test_distinct_virtual_cells_is_exact_and_below_path_count():
    cell = VirtualizedPolytopeCell(depth=2)
    assert cell.total_addressable_virtual_cells == 240 ** 2          # path count (upper bound)
    assert cell.distinct_virtual_cells() == 50_880                    # exact enumeration
    assert VirtualizedPolytopeCell(depth=1).distinct_virtual_cells() == 240


def test_distinct_virtual_cells_declines_when_intractable_or_unsupported():
    assert VirtualizedPolytopeCell(depth=5).distinct_virtual_cells() is None
    assert VirtualizedPolytopeCell(depth=2, scale_factor=0.3).distinct_virtual_cells() is None
