# Volume IV Worked Examples (Memory in Silicon)

Every numerical claim below corresponds 1-to-1 to a deterministic assertion in
`scripts/verify_vol4_worked_examples.py` (standard NumPy float64 / uint64 arithmetic;
no GPU required to reproduce).

1. **EX 1.1 — Blackwell SM 12.0 Roofline Ridge Point:**
   Verifies the compute-to-bandwidth ridge point for dense FP16 (`23.7 TFLOP/s`) over
   GDDR7 (`448.0 GB/s`):
   $$\text{Ridge AI} = \frac{23.7 \times 10^{12}}{448.0 \times 10^9} = 52.9018\text{ FLOP/byte}.$$

2. **EX 2.1 — NVMe-to-VRAM `io_uring` + `cudaHostRegister` Zero-Copy Speedup:**
   Verifies the measured $2.23\times$ streaming throughput gain (`2133.9 MB/s` vs.
   `957.0 MB/s` `dd` `QD=1` baseline) from `io_uring` `QD=8` into page-locked
   `cudaHostRegister` buffers.

3. **EX 3.1 — Custom CUDA $\mathfrak{so}(4)^8$ Cayley Warp Kernel Speedup:**
   Verifies the fused warp-register `so(4)^8` Cayley kernel latency (`0.050 ms`),
   achieving a $4.34\times$ speedup over unfused PyTorch `einsum` (`0.217 ms`) and
   a $1.64\times$ speedup over standard RoPE (`0.082 ms`).

4. **EX 4.1 — Two-Shell Leech $\Lambda_{24}$ `64`-Bit Word Packing (`2.6667 bpw`) & `1.054B` Sub-`410 MiB` Footprint:**
   Matches `lean/IMF/OrthogonalClutchSpec.lean::u64_two_shell_pack_roundtrip_and_bound`
   and `imf/triton_leech24_linear.py`:
   - Kissing shell size $\tau_{24} = 1{,}104 + 97{,}152 + 98{,}304 = 196{,}560 < 2^{18} = 262{,}144$.
   - One `uint64` word (`64` bits) losslessly packs `24` weights via:
     `idx1` (`18` bits) $+$ `idx2` (`18` bits) $+$ `sc16` (`16`-bit FP16 primary scale)
     $+$ `rat12` (`12`-bit residual ratio) $= 64$ bits, yielding
     $64 / 24 = 2.6667\text{ bits/weight}$ ($6.00\times$ raw weight compression vs. `16`-bit BF16/FP16).
   - Verifies lossless `uint64` pack/unpack round-trip across boundary and random `196,560`-shell indices,
     and confirms the Clean `1.054B` (`1280D / 12L / 8E`) checkpoint footprint drops from
     `2,010.58 MiB` (`BF16`) to `399.37 MiB` (`< 410 MiB` VRAM, $5.03\times$ end-to-end model compression
     including unquantized norms, biases, and router centroids).

5. **EX 5.1 — Unified `3:1` Hybrid $\mathcal{O}(1) + \mathcal{O}(W)$ Streaming Cache vs. Linear-in-$T$ Full-Attention KV Cache:**
   Matches the Stage 3 unified `IMFNextGenPolytopeLM` (`hybrid_recurrent_schedule=True`,
   `local_attn_every_n=4`, `local_window_size=64`):
   - In the `384D / 8L` (`6` heads, `d_h = 64`) model (`B = 1`), `6` recurrent layers hold
     fixed-size `short_conv` (`3 × 384`), `WY-SAVG` (`6 × 64 × 64`), and `SO(8)` Cayley
     (`4 × 8 × 8`) states, while `2` local-window layers cap their KV ring buffers at $W = 64$
     tokens and the symplectic clutch history caps at $W + 8 = 72$ tokens.
   - Measured live streaming cache state remains strictly invariant (`1,593.02 KiB` at
     $T = 512$, `1,593.02 KiB` at $T = 2{,}048$, `1,593.02 KiB` at $T = 8{,}192$; growth ratio
     $\mathbf{1.0000\times}$), whereas `Pure-RoPE` full-KV state grows at `13.50 KiB/token` from
     `8,448.00 KiB` ($T = 512$) to `112,128.00 KiB` ($T = 8{,}192$, $13.27\times$) and reaches
     `1,771,008.00 KiB` (`1,729.50 MiB` = `1.69 GiB`, $\mathbf{1{,}111.7\times}$ larger than the
     unified hybrid cache) at $T = 131{,}072$.

6. **EX 6.1 — Hamiltonian Symplectic Cayley $\mathfrak{sp}(2m, \mathbb{R}) \to \mathrm{Sp}(2m, \mathbb{R})$ 2-Form Invariance vs. Euclidean $\mathrm{O}(2m)$:**
   Matches `lean/IMF/OrthogonalClutchSpec.lean::hamiltonian_cayley_symplectic` and
   `complex_structure_hamiltonian_cayley_invariance`:
   - For canonical $J = \begin{psmallmatrix} 0 & I_m \\ -I_m & 0 \end{psmallmatrix}$
     ($J^\top J = I_{2m},\; J^2 = -I_{2m}$) and an asymmetric positive-definite / symmetric
     Hamiltonian $H = H^\top$ ($m = 4,\; 2m = 8$), $A = (-J) H = J^{-1} H$ satisfies
     $J A + A^\top J = 0$ (to $< 10^{-15}$) while $A^\top + A \ne 0$ when $J H \ne H J$.
   - Its Cayley map $U = (I + A)^{-1}(I - A)$ satisfies $\|U^\top J U - J\|_\infty < 10^{-14}$
     and preserves the symplectic 2-form $\omega(U x, U y) = (U x)^\top J (U y) = x^\top J y$
     to $< 10^{-14}$, while generally shearing Euclidean norm $\|U x\|_2 \ne \|x\|_2$ unless
     $[J, H] = 0$ (where $\mathrm{Sp}(2m, \mathbb{R}) \cap \mathrm{O}(2m) = \mathrm{U}(m)$).

Run with:
```bash
OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 .venv/bin/python scripts/verify_vol4_worked_examples.py
```
