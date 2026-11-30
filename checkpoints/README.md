# Checkpoints Inventory & Manifest

This directory contains and documents model weight artifacts for the **Interaction Model Foundations (IMF)** sovereign neural architecture.

## Checkpoint Architecture & Provenance

| Checkpoint File | Format | Actual Params | Status in Git | Notes / Architecture |
| :--- | :---: | :---: | :---: | :--- |
| `imf_foundation_1b.imf` | Container v1 | 1.14B | Tracked (LFS / Host) | Foundation 1.14B Coprocessor (`MODEL_CARD.md`) |
| `imf_foundation_1b.pt` | PyTorch | 1.14B | Tracked (Host) | PyTorch equivalent checkpoint |
| `imf_drafter_distilled_15m.imf` | Container v1 | 15.2M | Tracked | 15M Distilled Drafter for Speculative Decoding |
| `imf_drafter_distilled_15m_v2.imf` | Container v2 | 15.2M | Tracked | 15M Drafter with 128-byte header & metadata |
| `imf_foundation_7b_gosset.imf` | Container v1 | 225M | Tracked | 7B Gosset E8 sub-bit manifold checkpoint |
| `imf_foundation_7b_gosset_v2.imf` | Container v2 | 225M | Tracked | 7B Gosset v2 with formal proof cert |
| `imf_70b_plq_architecture.imf` | Container v1 | 4.5 GB | Tracked (Host) | 70B PLQ (4,096 Voronoi chambers) |
| `imf_foundation_100b_leech_mope.imf`| Container v1 | 442 KB | Tracked | 100B Leech $\Lambda_{24}$ MoPE structure |
| `imf_foundation_100b_leech_mope_v2.imf`| Container v2 | 505 KB | Tracked | 100B Leech v2 container |
| `imf_fluency_lm_4k.pt` | PyTorch | 496 MB | Tracked (Host) | 4K BPE Fluency checkpoint |
| `imf_scaled_125m_omni118.pt` | PyTorch | 412 MB | Tracked (Host) | Scaled 125M target model |
| `imf_drafter_distilled_15m.pt` | PyTorch | 17 MB | Tracked | Drafter PyTorch weights |
| `imf_omnilm_100_k4_flagship.pt` | PyTorch | 53 MB | Tracked (Host) | Flagship 100-expert k=4 checkpoint |
| `imf_omnilm_mope_flagship.pt` | PyTorch | 53 MB | Tracked (Host) | MoPE Flagship checkpoint |
| `imf_tinystories_higher_arity.pt` | PyTorch | 10 MB | Tracked (Host) | 3-Simplex hyperface demo weights |
| `imf_tinystories_checkpoint.pt` | PyTorch | 10 MB | Tracked (Host) | Base TinyStories checkpoint |

## Verification Invariant
All entry points (`imf_cli.py`, `generate.py`, `repl_imf.py`, `web_demo.py`, `serve_openai_compatible_api.py`) utilize `imf.ckpt.load_checkpoint()` or `imf.imf_model_loader` with `strict=True`, reporting exact parameter counts, file sizes, and SHA-256 digests. Silent fallback to random uninitialized weights is strictly prohibited.
