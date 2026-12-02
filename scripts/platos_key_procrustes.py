"""Plato's Key: Closed-Form Orthogonal Procrustes Alignment + Global Scale."""
import argparse
import json
import os
from typing import List, Tuple
import torch
import torch.nn.functional as F

SHARED_PROMPTS: List[str] = [
    "def fibonacci(n):\n    if n <= 1:\n        return n\n    return ",
    "theorem add_comm_nat (a b : Nat) : a + b = b + a := by\n  ",
    "Question: If a train travels 60 km in 1.5 hours, what is its average speed in km/h?\nAnswer: ",
    "Return a JSON object with keys 'status' and 'ok':\n",
    "def binary_search(arr, target):\n    lo, hi = 0, len(arr) - 1\n    while lo <= hi:\n        ",
    "theorem mul_one_nat (n : Nat) : n * 1 = n := by\n  ",
    "Explain why orthogonal Procrustes alignment preserves inner products between latent vectors.",
    "def quicksort(xs):\n    if len(xs) <= 1:\n        return xs\n    pivot = xs[0]\n    ",
    "theorem zero_add_nat (n : Nat) : 0 + n = n := by\n  ",
    "Compute the determinant of the 2x2 matrix [[3, 1], [2, 4]].\nAnswer: ",
    "class LRUCache:\n    def __init__(self, capacity: int):\n        self.cap = capacity\n        ",
    "lemma succ_pos_nat (n : Nat) : 0 < n + 1 := by\n  ",
    "Summarize the E8 root lattice Voronoi cell geometry in three sentences.",
    "def merge_sort(arr):\n    if len(arr) <= 1:\n        return arr\n    mid = len(arr) // 2\n    ",
    "theorem le_refl_nat (n : Nat) : n <= n := by\n  ",
    "What is the time complexity of heap sort in the worst case?\nAnswer: ",
    "import torch\nimport torch.nn as nn\nclass RMSNorm(nn.Module):\n    def forward(self, x):\n        ",
    "theorem and_comm_prop (p q : Prop) : p ∧ q → q ∧ p := by\n  ",
    "Describe the role of dual bias updates in Mixture-of-Experts load balancing.",
    "def is_palindrome(s: str) -> bool:\n    s = s.lower()\n    return ",
    "theorem or_comm_prop (p q : Prop) : p ∨ q → q ∨ p := by\n  ",
    "Calculate 17 * 23 step by step.\nAnswer: ",
    "def flatten_list(nested):\n    out = []\n    for item in nested:\n        ",
    "theorem eq_symm_nat (a b : Nat) (h : a = b) : b = a := by\n  ",
    "Why does Newton-Schulz orthogonalization stabilize deep transformer training?",
    "def top_k_indices(vals, k):\n    return sorted(range(len(vals)), key=lambda i: vals[i], reverse=True)[:k]",
    "theorem add_assoc_nat (a b c : Nat) : (a + b) + c = a + (b + c) := by\n  ",
    "What is the derivative of sin(x^2) with respect to x?\nAnswer: ",
    "def gcd(a: int, b: int) -> int:\n    while b:\n        a, b = b, a % b\n    return a",
    "theorem not_not_intro (p : Prop) (hp : p) : ¬¬p := by\n  ",
    "Explain how speculative decoding accelerates autoregressive language model inference.",
    "def matrix_transpose(m):\n    return [[m[r][c] for r in range(len(m))] for c in range(len(m[0]))]",
]


def fit_procrustes_map(H_donor: torch.Tensor, H_recip: torch.Tensor) -> Tuple[torch.Tensor, float]:
    """Fit R in O(d) and scalar alpha minimizing ||alpha * H_donor @ R - H_recip||_F."""
    H_d = H_donor.float()
    H_r = H_recip.float()
    U, _, Vt = torch.linalg.svd(H_d.T @ H_r, full_matrices=False)
    R = U @ Vt
    denom = float((H_d @ R).pow(2).sum().item())
    alpha = float(((H_d @ R) * H_r).sum().item()) / max(denom, 1e-8)
    return R, alpha


def extract_real_imf_procrustes(
    donor_imf: str = "checkpoints/imf_distilled_frontier.imf",
    donor_hf: str = "Qwen/Qwen2.5-0.5B-Instruct",
    recip_imf: str = "checkpoints/imf_nextgen_polytope_lm.imf",
    out_json: str = "benchmark_results/procrustes_real_imf_alignment.json",
) -> dict:
    """Extract real mid-layer activations from donor (896d/1536d) and recipient (768d) .imf v2 checkpoints."""
    from transformers import AutoModelForCausalLM, AutoTokenizer
    from imf.code_bpe_tokenizer import CodeBPETokenizer
    from imf.imf_container import IMFReader
    from imf.nextgen_polytope_lm import IMFNextGenPolytopeLM

    device = "cuda" if torch.cuda.is_available() else "cpu"

    # 1. Donor: Qwen2.5 in .imf v2
    q_tok = AutoTokenizer.from_pretrained(donor_hf)
    q_model = AutoModelForCausalLM.from_pretrained(donor_hf, dtype=torch.bfloat16).to(device)
    r_d = IMFReader(donor_imf)
    try:
        d_state = {k: r_d.read_tensor(k).to(device) for k in r_d.tensor_index.keys()}
    finally:
        r_d.close()
    q_model.load_state_dict(d_state, strict=False)
    q_model.eval()

    donor_acts = []
    with torch.no_grad():
        for prompt in SHARED_PROMPTS:
            ids = q_tok(prompt, return_tensors="pt").to(device)
            out = q_model(**ids, output_hidden_states=True)
            mid_idx = len(out.hidden_states) // 2
            donor_acts.append(out.hidden_states[mid_idx][0, -1, :].float().cpu())
    H_donor = torch.stack(donor_acts, dim=0)  # [N, 896]
    del q_model, d_state
    if torch.cuda.is_available():
        torch.cuda.empty_cache()

    # 2. Recipient: 768d IMFNextGenPolytopeLM in .imf v2
    tok_path = "checkpoints/code_bpe_tokenizer_v2.json" if os.path.exists("checkpoints/code_bpe_tokenizer_v2.json") else "checkpoints/hybrid_bpe_tokenizer_4k.json"
    c_tok = CodeBPETokenizer.load(tok_path)
    r_r = IMFReader(recip_imf)
    try:
        r_state = {k: r_r.read_tensor(k).to(device) for k in r_r.tensor_index.keys()}
    finally:
        r_r.close()
    d_model = int(r_state["tok_embed.weight"].shape[1])
    num_layers = 1 + max(int(k.split(".")[1]) for k in r_state if k.startswith("layers."))
    n_model = IMFNextGenPolytopeLM(
        vocab_size=len(c_tok.vocab), d_model=d_model, num_layers=num_layers, num_heads=8, num_experts=8, top_k=2
    ).to(device)
    n_model.load_state_dict(r_state, strict=False)
    n_model.eval()

    mid_layer = num_layers // 2
    recip_acts = []
    with torch.no_grad():
        for prompt in SHARED_PROMPTS:
            ids = torch.tensor([c_tok.encode(prompt)], dtype=torch.long, device=device)
            x = n_model.tok_embed(ids)
            prev_x = torch.zeros_like(x)
            for l_idx, blk in enumerate(n_model.layers):
                x_next, _ = blk(x, -0.1 * prev_x if n_model.use_nextgen_geometry else None)
                prev_x = x
                x = x_next
                if l_idx + 1 == mid_layer:
                    recip_acts.append(x[0, -1, :].float().cpu())
                    break
    H_recip = torch.stack(recip_acts, dim=0)  # [N, 768]
    del n_model, r_state
    if torch.cuda.is_available():
        torch.cuda.empty_cache()

    # Fit Procrustes on train split (24 prompts) and evaluate on held-out (8 prompts) + full set
    split = 24
    R_tr, alpha_tr = fit_procrustes_map(H_donor[:split], H_recip[:split])
    pred_tr = alpha_tr * (H_donor[:split] @ R_tr)
    pred_te = alpha_tr * (H_donor[split:] @ R_tr)
    train_rel_err = float((pred_tr - H_recip[:split]).norm().item() / H_recip[:split].norm().clamp(min=1e-8).item())
    test_rel_err = float((pred_te - H_recip[split:]).norm().item() / H_recip[split:].norm().clamp(min=1e-8).item())
    train_cos = float(F.cosine_similarity(pred_tr, H_recip[:split], dim=-1).mean().item())
    test_cos = float(F.cosine_similarity(pred_te, H_recip[split:], dim=-1).mean().item())

    R_full, alpha_full = fit_procrustes_map(H_donor, H_recip)
    pred_full = alpha_full * (H_donor @ R_full)
    full_rel_err = float((pred_full - H_recip).norm().item() / H_recip.norm().clamp(min=1e-8).item())
    full_cos = float(F.cosine_similarity(pred_full, H_recip, dim=-1).mean().item())

    report = {
        "measurement_class": "MEASURED_HARDWARE",
        "donor_imf": donor_imf,
        "recipient_imf": recip_imf,
        "n_prompts": len(SHARED_PROMPTS),
        "donor_shape": list(H_donor.shape),
        "recipient_shape": list(H_recip.shape),
        "R_shape": list(R_full.shape),
        "train_split": split,
        "alpha_train": round(alpha_tr, 6),
        "train_rel_err": round(train_rel_err, 6),
        "train_cos_sim": round(train_cos, 6),
        "test_rel_err": round(test_rel_err, 6),
        "test_cos_sim": round(test_cos, 6),
        "alpha_full": round(alpha_full, 6),
        "full_rel_err": round(full_rel_err, 6),
        "full_cos_sim": round(full_cos, 6),
    }
    os.makedirs("benchmark_results", exist_ok=True)
    with open(out_json, "w") as f:
        json.dump(report, f, indent=2)
    print(json.dumps(report, indent=2))
    return report


def main() -> None:
    ap = argparse.ArgumentParser(description="Plato's Key Procrustes Alignment Demo")
    ap.add_argument("--dim", type=int, default=768)
    ap.add_argument("--dim-donor", type=int, default=0, help="Optional donor width for cross-width Procrustes")
    ap.add_argument("--n-facts", type=int, default=512)
    ap.add_argument("--real-imf", action="store_true", help="Extract real mid-layer activations from donor & 768d .imf checkpoints")
    ap.add_argument("--donor-imf", default="checkpoints/imf_distilled_frontier.imf")
    ap.add_argument("--donor-hf", default="Qwen/Qwen2.5-0.5B-Instruct")
    ap.add_argument("--out-json", default="benchmark_results/procrustes_real_imf_alignment.json")
    args = ap.parse_args()

    if args.real_imf:
        extract_real_imf_procrustes(donor_imf=args.donor_imf, donor_hf=args.donor_hf, out_json=args.out_json)
        return

    torch.manual_seed(42)
    d_donor = args.dim_donor if args.dim_donor > 0 else args.dim
    Q, _ = torch.linalg.qr(torch.randn(d_donor, args.dim))
    H_d = torch.randn(args.n_facts, d_donor)
    H_r = 1.25 * (H_d @ Q)
    R, alpha = fit_procrustes_map(H_d, H_r)
    err = float((alpha * (H_d @ R) - H_r).norm().item() / H_r.norm().item())
    print(f"[+] Plato's Key Procrustes ({d_donor}->{args.dim}, n={args.n_facts}): alpha={alpha:.4f}, rel_err={err:.2e}")


if __name__ == "__main__":
    main()
