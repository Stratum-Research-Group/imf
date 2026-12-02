# Checkpoints Inventory & Manifest

This directory stores native `.imf` sub-bit containers (v1 & v2), PyTorch `.pt` checkpoints, BPE tokenizers, and evaluation reports for **Interaction Primitive Families (IMF)**.

## 1. Native `.imf` Containers (`21` Artifacts)

| Checkpoint File | Format | Disk Size | Provenance & Architectural Role |
| :--- | :---: | :---: | :--- |
| `imf_foundation_1b.imf` | Container v1 | `4,354.10 MiB` | Primary 1.14B Foundation Coprocessor (`MODEL_CARD.md`, 16L, $d=576$, 16 MoE experts) |
| `imf_70b_plq_architecture.imf` | Container v1 | `4,518.50 MiB` | 70B PLQ Voronoi chamber container (`2.58B` stored elements) |
| `imf_distilled_frontier_1.5b.imf` | Container v2 | `3,389.61 MiB` | 1.5B Distilled Frontier sub-bit model |
| `imf_distilled_frontier.imf` | Container v2 | `1,202.02 MiB` | Distilled Frontier intermediate sub-bit container |
| `imf_scaled_235m_fluency.imf` | Container v1 | `903.41 MiB` | 235M Fluency sub-bit model |
| `imf_nextgen_polytope_lm.imf` | Container v2 | `719.35 MiB` | Next-Gen Polytope LM sub-bit container |
| `imf_foundation_7b_gosset_v2.imf` | Container v2 | `224.06 MiB` | $E_8$ Gosset 240-root sub-bit container v2 (128-byte header + proof metadata) |
| `imf_foundation_7b_gosset.imf` | Container v1 | `224.02 MiB` | $E_8$ Gosset 240-root sub-bit container v1 |
| `imf_foundation_7b_distilled_step1000.imf` | Container v1 | `192.27 MiB` | Step-1000 distilled Gosset checkpoint |
| `qwen_2.5_72b_reasoning_core_full.imf` | Container v1 | `75.02 MiB` | Qwen-2.5 reasoning core sub-bit projection |
| `llama_3.3_70b_reasoning_core_full.imf` | Container v1 | `73.68 MiB` | LLaMA-3.3 reasoning core sub-bit projection |
| `imf_nextgen_polytope_demo.imf` | Container v2 | `30.62 MiB` | Next-Gen Polytope demonstration container |
| `imf_omnilm_100_k4_v2.imf` | Container v2 | `26.66 MiB` | OmniLM 100-expert $k=4$ Container v2 (`omnilm-100-v2`) |
| `imf_drafter_fluency_4k.imf` | Container v1 | `21.13 MiB` | 4K BPE speculative fluency drafter |
| `imf_drafter_distilled_15m_v2.imf` | Container v2 | `17.18 MiB` | 15.2M Distilled Speculative Drafter v2 |
| `imf_drafter_distilled_15m.imf` | Container v1 | `17.14 MiB` | 15.2M Distilled Speculative Drafter v1 |
| `llama_3.3_70b_reasoning_core.imf` | Container v1 | `8.20 MiB` | Compact LLaMA-3.3 reasoning core slice |
| `imf_foundation_100b_leech_mope_v2.imf` | Container v2 | `0.49 MiB` | Leech $\Lambda_{24}$ MoPE router/structural container v2 (`225,312` router elements) |
| `imf_foundation_100b_leech_mope.imf` | Container v1 | `0.43 MiB` | Leech $\Lambda_{24}$ MoPE router/structural container v1 |

## 2. PyTorch Checkpoints & Tokenizers

- **PyTorch Weights (`24` `.pt` files)**: Includes `imf_foundation_1b_sft.pt` (`4,354.28 MiB`), `imf_foundation_1b.pt` (`4,345.38 MiB`), `imf_hyper_distilled_latest.pt` (`1,955.25 MiB`), `imf_nextgen_polytope_lm.pt` (`1,426.65 MiB`), `imf_scaled_235m_fluency.pt` (`897.53 MiB`), `imf_sft_instruct_4k.pt` (`495.16 MiB`), `imf_fluency_lm_4k.pt` (`495.16 MiB`), `imf_scaled_125m_grpo_rl.pt` (`411.13 MiB`), `imf_scaled_125m_omni118.pt` (`411.13 MiB`), `imf_student_live_distilled.pt` (`128.98 MiB`), `imf_omnilm_100_k4_flagship.pt` (`52.81 MiB`), and `imf_traced_libtorch.pt` (`10.38 MiB`).
- **Tokenizers**: `hybrid_bpe_tokenizer_4k.json` (`4,096` vocab), `code_bpe_tokenizer_v2.json`, `code_bpe_tokenizer.json`, `bpe_tokenizer_reasoning.pt`, `imf_bpe.pt`.
- **Evaluation Reports**: `1b_sft_benchmark_results.json`, `honest_evaluation_results.json`, `cognitive_flow_benchmark_report.json`, `comprehensive_evaluation_report.json`, `swarm_long_horizon_benchmark_report.json`.

## 3. Strict Loading Invariant
All serving and CLI entry points (`scripts/serve_openai_compatible_api.py`, `imf/imf_model_loader.py`, `csrc/imf_reader.hpp`) verify container headers (v1/v2), parameter counts, and SHA-256 digests. Silent fallback to random uninitialized weights is prohibited unless `IMF_ALLOW_RANDOM_WEIGHTS=1` is explicitly set.
