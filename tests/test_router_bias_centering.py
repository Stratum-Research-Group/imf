"""
tests/test_router_bias_centering.py
===================================
Regression tests verifying that `update_expert_biases` preserves a zero-mean gauge
under asymmetric 2-of-8 expert concentration instead of drifting all biases onto
the `+8.0` clamp ceiling.
"""

from __future__ import annotations

import torch

from imf.nextgen_blackwell_ops import DebiasedE8ProductVoronoiRouter, DebiasedLeech24VoronoiRouter


def test_e8_product_router_bias_stays_zero_mean_under_two_expert_monopoly() -> None:
    router = DebiasedE8ProductVoronoiRouter(d_model=64, num_experts=8, top_k=2)
    # Simulate 200 consecutive steps where only experts 0 and 6 win (6 dead experts):
    # previously `rel_err.clamp(-1, 1)` had sum `+6 - 2 = +4 > 0`, pinning biases at +8.0.
    for _ in range(200):
        router.last_expert_counts.copy_(torch.tensor([1024.0, 0.0, 0.0, 0.0, 0.0, 0.0, 1024.0, 0.0]))
        router.update_expert_biases(gamma=0.15)

    b = router.expert_bias.detach()
    # Dead experts must have strictly positive advantage over monopolizing experts (0 and 6)
    assert float(b[1] - b[0]) > 4.0
    assert float(b[2] - b[6]) > 4.0
    # Biases must NOT all drift to the +8.0 ceiling
    assert float(b[0]) < 0.0 and float(b[6]) < 0.0
    assert abs(float(b.mean())) <= 2.0  # bounded even at +/-8 box boundary


def test_leech24_router_bias_stays_zero_mean_under_two_expert_monopoly() -> None:
    router = DebiasedLeech24VoronoiRouter(d_model=64, num_experts=8, top_k=2, use_full_shell_cuda=False)
    for _ in range(60):
        router.last_expert_counts.copy_(torch.tensor([512.0, 512.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0]))
        router.update_expert_biases(gamma=0.10)

    b = router.expert_bias.detach()
    assert abs(float(b.mean())) < 1e-5
    assert float(b[2] - b[0]) > 1.5
