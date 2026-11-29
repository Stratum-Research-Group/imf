#!/usr/bin/env python3
"""Batched products of random unipotent (Stokes-like) matrices; checks det==1 and measures GFLOPS."""
import time, torch
dev = "cuda" if torch.cuda.is_available() else "cpu"
B, N = 512, 256
U = torch.triu(torch.randn(B, N, N, device=dev) * 0.01, 1) + torch.eye(N, device=dev)
L = U.transpose(1, 2).contiguous()
for _ in range(5): torch.bmm(U, L)
if dev == "cuda": torch.cuda.synchronize()
it = 200; t = time.perf_counter()
for _ in range(it): M = torch.bmm(U, L)
if dev == "cuda": torch.cuda.synchronize()
e = time.perf_counter() - t
ld = torch.linalg.slogdet(M[:8].double())[1].abs().max().item()
print(f"device={dev} elapsed={e:.3f}s GFLOPS={2*B*N**3*it/e/1e9:.1f} max|logdet|={ld:.2e}")
