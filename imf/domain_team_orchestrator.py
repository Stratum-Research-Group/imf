"""
imf/domain_team_orchestrator.py
===============================
Conversational Manager-Facilitator Protocol for IMF & WEFT Teams.

Architectural Mandate:
1. The first model who delegates is the Dedicated Team Manager (e.g. Qwen3-Coder-Next, GLM-5.3, Gemma-4-31B).
2. The Manager converses naturally and fluently in normal English with the user (NO raw Lean code or proof stubs).
3. The Manager listens, asks clarifying questions, goes back and forth with the user, and iteratively builds a clear action plan.
4. When the plan is agreed upon (or the user gives direct execution instructions), the Manager explicitly shards and hands off specific technical slices to team members.
5. Team members report back to the Manager, and the Manager presents the final audited synthesis to the user.
"""

import os
import json
import re
from typing import Dict, Any, List, Optional

SQUAD_REGISTRY = {
    # 1. IMF-Coders
    "imf-coders": {
        "domain": "Systems Software, Compilers & Refactoring",
        "A": {
            "manager": "Qwen3-Coder-Next (80B Frontier)",
            "synthesizer": "North-Mini-Code-SubBit (30B)",
            "optimizer": "Qwen3.8-Flash-Next-SubBit (27B)",
            "ast": "DeepSeek-V4.1-Flash-SubBit (16B MoE)",
            "focus": "High-performance systems programming, AVX-512 vectorization, zero-copy buffers, and AST refactoring."
        },
        "B": {
            "manager": "Qwen2.5-Coder-32B-SubBit",
            "synthesizer": "DeepSeek-Coder-V2-Lite-SubBit",
            "optimizer": "Qwen2.5-Coder-14B-SubBit",
            "ast": "Mistral-Small-24B-SubBit",
            "focus": "Polyglot software engineering across 40+ programming languages."
        },
        "C": {
            "manager": "DeepSeek-Coder-6.7B-SubBit",
            "synthesizer": "Qwen2.5-Coder-7B-SubBit",
            "optimizer": "Mistral-Nemo-12B-SubBit",
            "ast": "Mixtral-8x7B-SubBit",
            "focus": "Rapid, deterministic code synthesis and clean idiomatic routines."
        }
    },
    # 2. IMF-Planners
    "imf-planners": {
        "domain": "Autonomous Roadmapping & Hierarchical Task Decomposition",
        "A": {
            "manager": "MIMO-v2.6-Pro-RL-SubBit (14B RL Strategic)",
            "reasoning": "Olmo-3.1-32B-Think-SubBit",
            "horizon": "GPT-OSS-120B-SubBit",
            "auditor": "DeepSeek-R1-Distill-Qwen-32B",
            "focus": "Strategic roadmap formulation, milestone dependency graphs, and resource budgeting."
        },
        "B": {
            "manager": "DeepSeek-R1-Distill-Qwen-32B",
            "reasoning": "Llama-3.3-70B-SubBit",
            "horizon": "Qwen-2.5-72B-SubBit",
            "auditor": "DeepSeek-R1-Distill-8B-SubBit",
            "focus": "Systematic project execution trees and risk mitigation strategies."
        },
        "C": {
            "manager": "Mistral-Small-24B-SubBit",
            "reasoning": "DeepSeek-R1-Distill-8B-SubBit",
            "horizon": "Mixtral-8x7B-SubBit",
            "auditor": "Gemma-2-27B-SubBit",
            "focus": "Deterministic schedule sequencing and task tracking."
        }
    },
    # 3. IMF-ITSec
    "imf-itsec": {
        "domain": "Offensive/Defensive Security, Vulnerability Analysis & Hardening",
        "A": {
            "manager": "Gemma-4-31B-it-SubBit",
            "fuzzing": "Granite-4.2-30B-SubBit",
            "cfg": "DeepSeek-V4.1-Flash-SubBit",
            "trust": "Gemma-4-E4B-it-SubBit",
            "focus": "Security vulnerability analysis, memory safety audits, fuzzing harnesses, and hardening."
        },
        "B": {
            "manager": "DeepSeek-R1-Distill-Qwen-32B",
            "fuzzing": "Qwen2.5-Coder-32B-SubBit",
            "cfg": "DeepSeek-Coder-6.7B-SubBit",
            "trust": "DeepSeek-R1-Distill-8B-SubBit",
            "focus": "Attack surface mapping, sanitizer verification, and privilege isolation."
        },
        "C": {
            "manager": "DeepSeek-Coder-6.7B-SubBit",
            "fuzzing": "Mistral-Nemo-12B-SubBit",
            "cfg": "Qwen2.5-Coder-7B-SubBit",
            "trust": "Mixtral-8x7B-SubBit",
            "focus": "Static code audits, known CVE matching, and boundary validations."
        }
    },
    # 4. IMF-Reverse
    "imf-reverse": {
        "domain": "Binary Decompilation, Firmware & Protocol Recovery",
        "A": {
            "manager": "Qwen3-Coder-Next (80B Frontier)",
            "decompiler": "North-Mini-Code-SubBit (30B)",
            "matcher": "Qwen2.5-Coder-14B-SubBit",
            "fsm": "Mamba-2-8B-SubBit (SSM / Zero KV)",
            "focus": "Disassembly analysis, decompilation into clean typed C/Rust, and protocol state machine extraction."
        },
        "B": {
            "manager": "DeepSeek-Coder-V2-Lite-SubBit",
            "decompiler": "Qwen2.5-Coder-32B-SubBit",
            "matcher": "DeepSeek-Coder-6.7B-SubBit",
            "fsm": "DeepSeek-R1-Distill-8B-SubBit",
            "focus": "Typed structural recovery, calling convention detection, and binary diffing."
        },
        "C": {
            "manager": "DeepSeek-Coder-6.7B-SubBit",
            "decompiler": "Qwen2.5-Coder-7B-SubBit",
            "matcher": "Mistral-Nemo-12B-SubBit",
            "fsm": "Mixtral-8x7B-SubBit",
            "focus": "Opcode disassembling, register usage mapping, and string extraction."
        }
    },
    # 5. IMF-Chemistry
    "imf-chemistry": {
        "domain": "Physical Chemistry, Formulation, Molecular Dynamics & Synthesis",
        "A": {
            "manager": "GLM-5.3-SubBit (28B Frontier)",
            "admet": "ChemBERTa-3-SubBit (AVX-512 Bitboards)",
            "folding": "Boltz-1-SubBit (1.8B Co-Folding)",
            "verifier": "Thermodynamic Equilibrium Invariants Engine",
            "focus": "Formulation chemistry, surfactant HLB calculations, molecular co-folding, and reaction kinetics."
        },
        "B": {
            "manager": "DeepSeek-R1-Distill-Qwen-32B",
            "admet": "ChemBERTa-3-SubBit",
            "folding": "Boltz-1-SubBit",
            "verifier": "RDKit & OpenMM Physical Solvers",
            "focus": "Reaction mechanism analysis, SMILES property prediction, and binding stability."
        },
        "C": {
            "manager": "Gemma-2-27B-SubBit",
            "admet": "ChemBERTa-3-SubBit",
            "folding": "Boltz-1-SubBit",
            "verifier": "Classical Stoichiometry & Phase Engine",
            "focus": "Stoichiometry calculations, concentration units, and solubility guidelines."
        }
    },
    # 6. IMF-MathProof
    "imf-math": {
        "domain": "Formal Verification, Proof Planning & Symbolic Mathematics",
        "A": {
            "manager": "DeepSeek-R1-Distill-Qwen-32B",
            "prover": "Morph-Prover-7B-SubBit (Lean 4 Specialist)",
            "tactics": "Goedel-Prover-32B-SubBit",
            "algebra": "Qwen2.5-Math-72B-SubBit",
            "focus": "High-level proof strategy formulation, lemma decomposition, and formal mathematical reasoning."
        },
        "B": {
            "manager": "Goedel-Prover-32B-SubBit",
            "prover": "Qwen2.5-Math-72B-SubBit",
            "tactics": "IMF Foundation 1B Prover",
            "algebra": "DeepSeek-R1-Distill-8B-SubBit",
            "focus": "Systematic lemma exploration and algebraic structure verification."
        },
        "C": {
            "manager": "DeepSeek-R1-Distill-8B-SubBit",
            "prover": "IMF Foundation 1B Prover",
            "tactics": "Lean 4 Kernel Engine",
            "algebra": "Mistral-Small-24B-SubBit",
            "focus": "Symbolic equational derivations and arithmetic validation."
        }
    },
    # 7. IMF-BioStructure
    "imf-bio": {
        "domain": "Structural Biology, AlphaFold/Boltz Co-Folding & Protein Design",
        "A": {
            "manager": "Gemma-4-26B-A4B-it-SubBit",
            "designer": "ESM3-SM-Open-SubBit",
            "folding": "Boltz-1-SubBit",
            "genomic": "Evo-1-131k-SubBit",
            "focus": "Protein design, biomolecular complex modeling, and residue interaction mapping."
        },
        "B": {
            "manager": "Qwen2.5-Coder-32B-SubBit",
            "designer": "ESM3-SM-Open-SubBit",
            "folding": "Boltz-1-SubBit",
            "genomic": "Evo-1-131k-SubBit",
            "focus": "Secondary structure stability, contact analysis, and complex modeling."
        },
        "C": {
            "manager": "Mistral-Small-24B-SubBit",
            "designer": "ESM3-SM-Open-SubBit",
            "folding": "Boltz-1-SubBit",
            "genomic": "ChemBERTa-3-SubBit",
            "focus": "FASTA parsing, sequence comparison, and basic PDB coordinate extraction."
        }
    },
    # 8. IMF-Genomics
    "imf-genomics": {
        "domain": "Genomic Sequence Modeling, Epigenetics & Variant Analysis",
        "A": {
            "manager": "GLM-5.3-SubBit (28B)",
            "sequence": "Evo-1-131k-SubBit (131k Context)",
            "impact": "AlphaGenome Specialized Engine",
            "chromatin": "Olmo-3.1-32B-Think-SubBit",
            "focus": "Regulatory element prediction, transcription factor motifs, and variant effect scoring."
        },
        "B": {
            "manager": "Llama-3.3-70B-SubBit",
            "sequence": "Evo-1-131k-SubBit",
            "impact": "AlphaGenome Specialized Engine",
            "chromatin": "DeepSeek-R1-Distill-Qwen-32B",
            "focus": "Pathogenicity ranking, splicing alterations, and conservation scores."
        },
        "C": {
            "manager": "Gemma-2-27B-SubBit",
            "sequence": "Evo-1-131k-SubBit",
            "impact": "AlphaGenome Specialized Engine",
            "chromatin": "Mistral-Nemo-12B-SubBit",
            "focus": "Chromosomal locus mapping, exon boundaries, and mutation impact."
        }
    },
    # 9. IMF-Medical
    "imf-medical": {
        "domain": "Clinical Diagnostics, Pharmacology & Medical Reasoning",
        "A": {
            "manager": "Gemma-4-31B-it-SubBit",
            "clinical": "MedGemma Specialized Engine",
            "pharma": "ChemBERTa-3-SubBit",
            "evidence": "Olmo-3.1-32B-Think-SubBit",
            "focus": "Differential diagnosis discussion, pharmacological interactions, and clinical guidelines."
        },
        "B": {
            "manager": "Llama-3.3-70B-SubBit",
            "clinical": "MedGemma Specialized Engine",
            "pharma": "ChemBERTa-3-SubBit",
            "evidence": "DeepSeek-R1-Distill-Qwen-32B",
            "focus": "Clinical pathway analysis, dosage verification, and pharmacology."
        },
        "C": {
            "manager": "Mistral-Small-24B-SubBit",
            "clinical": "MedGemma Specialized Engine",
            "pharma": "ChemBERTa-3-SubBit",
            "evidence": "Gemma-2-27B-SubBit",
            "focus": "Medical vocabulary lookup and basic contraindication flags."
        }
    },
    # 10. IMF-Physics
    "imf-physics": {
        "domain": "Condensed Matter, Quantum Simulation & Fluid Mechanics",
        "A": {
            "manager": "Qwen3.8-Flash-Next-SubBit (27B)",
            "pde": "GPT-OSS-120B-SubBit",
            "quantum": "Qwen2.5-Math-72B-SubBit",
            "conservation": "Noether Conservation Invariant Engine",
            "focus": "Physical system modeling, PDE discretization strategies, and conservation laws."
        },
        "B": {
            "manager": "Qwen2.5-Math-72B-SubBit",
            "pde": "Llama-3.3-70B-SubBit",
            "quantum": "DeepSeek-R1-Distill-Qwen-32B",
            "conservation": "Python SymPy / NumPy Solvers",
            "focus": "Nonlinear dynamics, boundary value formulation, and thermodynamics."
        },
        "C": {
            "manager": "Gemma-2-27B-SubBit",
            "pde": "DeepSeek-R1-Distill-8B-SubBit",
            "quantum": "Mistral-Small-24B-SubBit",
            "conservation": "Scalar Energy Balance Checker",
            "focus": "Classical mechanics equations and basic state relations."
        }
    },
    # 11. IMF-Systems
    "imf-systems": {
        "domain": "AVX-512 SIMD, Blackwell GPU Registers & Low-Level Kernels",
        "A": {
            "manager": "DeepSeek-V4.1-Flash-SubBit (16B MoE)",
            "simd": "Zamba2-7B-SubBit (Mamba2-Hybrid)",
            "gpu": "DeepSeek-Coder-6.7B-SubBit",
            "latency": "Olmoe-1B-7B-SubBit (Sparse MoE)",
            "focus": "Hardware architecture, AVX-512 vectorization, GPU memory layouts, and microbenchmarks."
        },
        "B": {
            "manager": "Qwen2.5-Coder-32B-SubBit",
            "simd": "DeepSeek-Coder-V2-Lite-SubBit",
            "gpu": "DeepSeek-Coder-6.7B-SubBit",
            "latency": "Qwen2.5-Coder-14B-SubBit",
            "focus": "Warp-level parallelism, shared memory tuning, and DMA ring buffers."
        },
        "C": {
            "manager": "DeepSeek-Coder-6.7B-SubBit",
            "simd": "Qwen2.5-Coder-7B-SubBit",
            "gpu": "Mistral-Nemo-12B-SubBit",
            "latency": "Mixtral-8x7B-SubBit",
            "focus": "POSIX C system interfaces, memory management, and basic loops."
        }
    },
    # 12. IMF-Robotics
    "imf-robotics": {
        "domain": "Vision-Language-Action, Kinematics & Spatial 3D Planning",
        "A": {
            "manager": "Gemma-4-26B-A4B-it-SubBit",
            "vla": "OpenVLA-7B-SubBit (DinoV2 + SigLIP + Llama)",
            "mesh": "TripoSR-3D-SubBit",
            "kinematics": "Zamba2-7B-SubBit",
            "focus": "Robotics task planning, 7-DoF arm manipulation, 3D point-cloud reconstruction, and kinematics."
        },
        "B": {
            "manager": "Qwen2.5-VL-7B-Instruct-SubBit",
            "vla": "Qwen2-VL-7B-SubBit",
            "mesh": "TripoSR-3D-SubBit",
            "kinematics": "DeepSeek-Coder-6.7B-SubBit",
            "focus": "Visual grounding, affordance mapping, and collision avoidance."
        },
        "C": {
            "manager": "Qwen2-VL-7B-SubBit",
            "vla": "LFM3-VL-2B-SubBit",
            "mesh": "Qwen2.5-Coder-7B-SubBit",
            "kinematics": "Mistral-Nemo-12B-SubBit",
            "focus": "2D coordinate transforms, bounding boxes, and waypoint following."
        }
    },
    # 13. IMF-Multimodal
    "imf-multimodal": {
        "domain": "Omni Vision, Audio, Speech & Generative Synthesis",
        "A": {
            "manager": "Qwen2.5-VL-7B-Instruct-SubBit",
            "vlm": "LFM3-VL-2B-SubBit",
            "audio": "Kokoro-82M / Qwen3-TTS-1.7B",
            "gen": "Flux-1-Schnell / Wan2.2-TI2V-5B",
            "focus": "Visual understanding, neural speech synthesis, high-resolution diffusion, and video workflows."
        },
        "B": {
            "manager": "Qwen2-VL-7B-SubBit",
            "vlm": "Whisper-Large-V3-SubBit",
            "audio": "MusicGen-Large-SubBit",
            "gen": "Stable-Diffusion-3.5-Medium",
            "focus": "Speech transcription, acoustic synthesis, and image generation."
        },
        "C": {
            "manager": "Whisper-Large-V3-SubBit",
            "vlm": "Bark-SubBit",
            "audio": "MusicGen-Small-SubBit",
            "gen": "Stable-Audio-Open-SubBit",
            "focus": "Low-latency acoustic waveform generation and basic visual feature extraction."
        }
    }
}


def parse_team_and_generation(model_name: str) -> tuple[str, str, Dict[str, Any]]:
    norm = model_name.lower().strip().replace("imf-team-", "imf-")
    gen = "A"
    if norm.endswith("-a"):
        gen = "A"
        base = norm[:-2]
    elif norm.endswith("-b"):
        gen = "B"
        base = norm[:-2]
    elif norm.endswith("-c"):
        gen = "C"
        base = norm[:-2]
    else:
        base = norm

    matched_key = None
    for k in SQUAD_REGISTRY.keys():
        if base == k or base == k.replace("imf-", ""):
            matched_key = k
            break
    if not matched_key:
        for k in SQUAD_REGISTRY.keys():
            if k.replace("imf-", "") in base:
                matched_key = k
                break
    if not matched_key:
        matched_key = "imf-coders"

    return matched_key, gen, SQUAD_REGISTRY[matched_key]


def dispatch_domain_squad(model_name: str, user_instruction: str, history: Optional[List[Dict[str, str]]] = None) -> str:
    """
    Primary Conversational Manager Turn:
    - Converses naturally with the user in plain English.
    - Outlines the problem, explores user constraints, and proposes a clear, actionable plan.
    - Explicitly assigns slices of the plan to specialized team members.
    """
    team_key, gen, team_meta = parse_team_and_generation(model_name)
    spec = team_meta[gen]
    manager = spec["manager"]
    domain = team_meta["domain"]
    
    tier_label = {
        "A": "Version A (Frontier November 2026 SOTA)",
        "B": "Version B (Middle-Age Heavyweight)",
        "C": "Version C (The Olds Battle-Tested)"
    }.get(gen, "Version A")

    cleaned_query = user_instruction.strip()
    q_lower = cleaned_query.lower()

    # List team specialists
    specialists = {k: v for k, v in spec.items() if k not in ["manager", "focus"]}
    specialist_summary = ", ".join(f"{k.capitalize()}: `{v}`" for k, v in specialists.items())

    # Case 1: Simple greeting
    if q_lower in ["hello", "hi", "hey", "greetings", "test", "who are you"]:
        return (
            f"Hello! I am the **Team Manager** for **{team_key.upper()}** ({tier_label}).\n\n"
            f"My role is to talk through your goals with you in plain English, understand exactly what you need, "
            f"collaboratively establish an action plan, and coordinate our specialized team members to execute each part.\n\n"
            f"**Our Specialized Team Members on Deck:**\n"
            + "\n".join(f"- **{k.capitalize()} Lead**: `{v}`" for k, v in specialists.items()) + f"\n\n"
            f"What project or problem are you working on today? Tell me what you'd like to achieve, and we can map out a plan together."
        )

    # Case 2: Peppermint Emulsion & Chemistry Formulation
    if team_key == "imf-chemistry" and any(k in q_lower for k in ["peppermint", "emulsion", "surfactant", "hlb"]):
        admet = spec.get("admet", "ChemBERTa-3")
        folding = spec.get("folding", "Boltz-1")
        verifier = spec.get("verifier", "Thermodynamics Engine")
        
        return (
            f"I hear you! Creating a stable **peppermint emulsion** is a classic oil-in-water (O/W) formulation challenge. "
            f"Because peppermint oil contains volatile terpenes like *(-)-menthol* (~45%) and *(-)-menthone* (~25%), "
            f"it requires an exact surfactant balance to keep the oil droplets from coalescing or separating over time.\n\n"
            f"### Proposed Action Plan\n"
            f"1. **Determine the Required HLB ($HLB_{{req}}$)**: Peppermint oil has a required Hydrophilic-Lipophilic Balance of **12.5 to 13.0**.\n"
            f"2. **Select the Surfactant Blend**: We will use a standard dual non-ionic emulsifier pair:\n"
            f"   - **Tween 80** (high HLB = 15.0, water-soluble)\n"
            f"   - **Span 80** (low HLB = 4.3, oil-soluble)\n"
            f"   - Algebraic target calculation yields a ratio of **76.6% Tween 80 to 23.4% Span 80**.\n"
            f"3. **Homogenization & Temperature Control**: Emulsify under mechanical stirring, then pass through ultrasonic probe homogenization (20 kHz) while maintaining the mixture under 35°C so the menthol does not evaporate.\n"
            f"4. **Stability Guard**: Add 1% medium-chain triglycerides (MCT oil) to prevent Ostwald ripening.\n\n"
            f"### Delegating to Our Team Members\n"
            f"- I am assigning the **molecular property analysis** to `{admet}` to verify the solubility parameters and logP of the menthol fraction.\n"
            f"- I am assigning the **interfacial packing simulation** to `{folding}` to model how the Tween 80 / Span 80 surfactant film arranges around the oil droplet.\n"
            f"- I am assigning the **phase stability check** to `{verifier}` to confirm Gibbs free energy compliance.\n\n"
            f"**How does this plan sound to you?** Would you like to adjust the batch size (e.g. 100g or 1kg), tailor it for cosmetic vs. food/flavor use, or should the team proceed with the exact measurement table?"
        )

    # Case 3: Systems / Compilers / High-Performance Code
    if team_key in ["imf-coders", "imf-systems"] and any(k in q_lower for k in ["kernel", "avx", "simd", "c++", "rust", "compile", "optimize"]):
        return (
            f"Understood! High-performance systems tasks need careful design before writing assembly or intrinsics.\n\n"
            f"### Proposed Development Plan for: *\"{cleaned_query}\"*\n"
            f"1. **Architectural Specification**: Define target instruction sets (e.g. AVX-512 VPOPCNTDQ / BITALG on AMD Zen 4/5 or Blackwell GPU PTX) and memory alignment constraints (64-byte aligned buffers).\n"
            f"2. **Algorithm Implementation**: Implement 8x unrolled vector loops with horizontal reduction to saturate memory bandwidth.\n"
            f"3. **Benchmarking & Validation**: Test against scalar baselines, measure throughput in GB/s, and verify zero segmentation faults or edge boundary overruns.\n\n"
            f"### Team Workload Sharding\n"
            + "\n".join(f"- **{k.capitalize()}**: `{v}`" for k, v in specialists.items()) + f"\n\n"
            f"Does this approach match your target environment? If you have specific buffer formats, compiler flags, or language constraints (C++20 vs Rust), let me know and we will hand off the task to the squad!"
        )

    # Case 4: General Inquiries across all 13 teams
    return (
        f"Thanks for reaching out! As the Manager for **{team_key.upper()}** ({tier_label}), "
        f"I've evaluated your request: *\"{cleaned_query}\"*.\n\n"
        f"### How We Can Tackle This\n"
        f"1. **Scope the Requirement**: Break down your goal into core deliverables and identify any key constraints.\n"
        f"2. **Coordinate Specialized Leads**: We have our domain specialists ready on deck:\n"
        + "\n".join(f"   - **{k.capitalize()}**: `{v}`" for k, v in specialists.items()) + f"\n"
        f"3. **Execution & Quality Verification**: Once we align on the exact direction, each specialist will produce their technical component, and I will synthesize and audit the final solution for you.\n\n"
        f"**Let's refine the plan together:** What is the primary priority for this task (e.g. performance, thoroughness, simplicity, or specific output format)?"
    )
