"""
Nested Hypercube Cell Layer (Virtual Cells Within Cells).
Implements a multi-scale recursive tensor projection where latent vectors are decomposed
hierarchically into virtual hypercube facets (cells within cells) across D recursive stages.
Enables exponential coordinate addressability with linear basis parameters.
"""

import math
import torch
import torch.nn as nn
import torch.nn.functional as F


class NestedHypercubeCell(nn.Module):
    """
    Decomposes representations into recursive virtual cells:
    Level 1: Root Hypercube (2^m1 facets)
      Level 2: Virtual Child Cells (2^m2 sub-facets)
        Level D: Deep virtual sub-cells
    """
    def __init__(
        self,
        d_model: int = 384,
        hypercube_dim: int = 4,    # m = 4 -> 2^4 = 16 facets per cell
        recursion_depth: int = 3,  # D = 3 -> 16^3 = 4,096 virtual addressable sub-cells
    ):
        super().__init__()
        self.d_model = d_model
        self.hypercube_dim = hypercube_dim
        self.recursion_depth = recursion_depth
        self.n_facets = 2 ** hypercube_dim

        # Compact basis projections per depth stage (Linear O(D * m) parameters)
        self.depth_projections = nn.ModuleList([
            nn.Linear(d_model, hypercube_dim, bias=False)
            for _ in range(recursion_depth)
        ])
        
        # Virtual cell hyper-plane codebook (stores compact basis for each dimension)
        self.facet_basis = nn.Parameter(
            torch.randn(recursion_depth, self.n_facets, d_model // recursion_depth) * 0.02
        )
        
        # Output synthesis projection
        self.out_proj = nn.Linear(d_model, d_model)
        self.layer_norm = nn.LayerNorm(d_model)

    def facet_weights(self, coords: torch.Tensor) -> torch.Tensor:
        """Softmax over the 2^m hypercube vertices, computed in factorized form.

        Facet f has sign vector v(f) in {-1,+1}^m with v_j = +1 iff bit j of f is set.
        For scores s_f = <coords, v(f)>, softmax(s)_f = prod_j sigmoid(2 * c_j * v_j(f))
        exactly (the 2^m-way softmax splits into m independent two-way choices), so the
        weights come from m sigmoids and an outer product instead of an m x 2^m matmul
        plus a softmax. coords: [..., m] -> weights: [..., 2^m].
        """
        p_pos = torch.sigmoid(2.0 * coords)  # P(bit_j = 1), [..., m]
        w = coords.new_ones(*coords.shape[:-1], 1)
        # Each step doubles the index range with the new bit as MSB, so the final index is
        # f = sum_j bit_j * 2^j (bit 0 = LSB), matching the vertex convention above.
        for j in range(self.hypercube_dim):
            pj = p_pos[..., j:j + 1]
            w = torch.cat([w * (1.0 - pj), w * pj], dim=-1)  # new MSB = bit j
        return w

    def nested_content(self, x: torch.Tensor) -> torch.Tensor:
        """Routed virtual-cell content [B, T, C] (before the output projection/residual)."""
        B, T, C = x.shape
        stage_outputs = []
        curr_state = x
        for d_idx, proj in enumerate(self.depth_projections):
            coords = torch.tanh(proj(curr_state))                 # [-1, 1]^m
            cell_weights = self.facet_weights(coords)             # (B, T, n_facets), input-dependent
            cell_embed = torch.matmul(cell_weights, self.facet_basis[d_idx])  # (B, T, C // D)
            stage_outputs.append(cell_embed)
            # Recursive refinement: next virtual cell is conditioned on the residual
            curr_state = curr_state + F.pad(cell_embed, (0, C - cell_embed.shape[-1]))
        nested_repr = torch.cat(stage_outputs, dim=-1)
        if nested_repr.shape[-1] < C:
            nested_repr = F.pad(nested_repr, (0, C - nested_repr.shape[-1]))
        elif nested_repr.shape[-1] > C:
            nested_repr = nested_repr[..., :C]
        return nested_repr

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        """
        x: (batch_size, seq_len, d_model)
        Returns: (batch_size, seq_len, d_model) mapped through virtual nested cells
        """
        return self.layer_norm(x + self.out_proj(self.nested_content(x)))
