"""Prompt-Quality & Reasoning Benchmark Suite for IMFNextGenPolytopeLM."""
import json
import os
import time
import torch
from imf.code_bpe_tokenizer import CodeBPETokenizer
from imf.imf_container import IMFReader
from imf.nextgen_polytope_lm import IMFNextGenPolytopeLM

PROMPTS = [
    ("python_fib", "def fibonacci(n):\n    if n <= 1:\n        return n\n    return "),
    ("lean4_comm", "theorem add_comm_nat (a b : Nat) : a + b = b + a := by\n  "),
    ("arithmetic_speed", "Question: If a train travels 60 km in 1.5 hours, what is its average speed in km/h?\nAnswer: "),
    ("instruction_json", "Return a JSON object with keys 'status' and 'ok':\n"),
]


def main() -> None:
    import argparse
    ap = argparse.ArgumentParser(description="IMF Prompt-Quality Benchmark")
    ap.add_argument("--frontier", action="store_true", help="Benchmark checkpoints/imf_distilled_frontier_1.5b.imf")
    ap.add_argument("--use-molt-kv", action="store_true", help="Enable MoLT-KV selective cross-loop memory")
    args = ap.parse_args()

    device = "cuda" if torch.cuda.is_available() else "cpu"
    if args.frontier:
        from transformers import AutoTokenizer, AutoModelForCausalLM
        tok = AutoTokenizer.from_pretrained("Qwen/Qwen2.5-1.5B-Instruct")
        model = AutoModelForCausalLM.from_pretrained("Qwen/Qwen2.5-1.5B-Instruct", dtype=torch.bfloat16).to(device)
        r = IMFReader("checkpoints/imf_distilled_frontier_1.5b.imf")
        try:
            state = {n: r.read_tensor(n).to(device) for n in r.tensor_index.keys()}
        finally:
            r.close()
        model.load_state_dict(state, strict=False)
        model.eval()
        results = []
        for name, prompt in PROMPTS:
            ids = tok(prompt, return_tensors="pt").to(device)
            t0 = time.perf_counter()
            with torch.no_grad():
                out = model.generate(**ids, max_new_tokens=24, do_sample=False)
            dt = time.perf_counter() - t0
            results.append({"name": name, "completion": tok.decode(out[0], skip_special_tokens=True), "tok_s": round(24.0 / max(dt, 1e-6), 2)})
        print(json.dumps(results, indent=2))
        return
    tok_path = "checkpoints/code_bpe_tokenizer_v2.json" if os.path.exists("checkpoints/code_bpe_tokenizer_v2.json") else "checkpoints/hybrid_bpe_tokenizer_4k.json"
    tok = CodeBPETokenizer.load(tok_path)
    reader = IMFReader("checkpoints/imf_nextgen_polytope_lm.imf")
    try:
        state = {name: reader.read_tensor(name).to(device) for name in reader.tensor_index.keys()}
    finally:
        reader.close()
    d_model = int(state["tok_embed.weight"].shape[1])
    num_layers = 1 + max(int(k.split(".")[1]) for k in state if k.startswith("layers."))
    model = IMFNextGenPolytopeLM(
        vocab_size=len(tok.vocab), d_model=d_model, num_layers=num_layers, num_heads=8, num_experts=8, top_k=2
    ).to(device)
    model.load_state_dict(state, strict=False)
    model.eval()

    results = []
    for name, prompt in PROMPTS:
        ids = torch.tensor([tok.encode(prompt)], dtype=torch.long, device=device)
        t0 = time.perf_counter()
        with torch.no_grad():
            out_ids = model.generate_rolling(ids, max_new_tokens=24)
        dt = time.perf_counter() - t0
        completion = tok.decode(out_ids[0].tolist())
        results.append({
            "name": name,
            "prompt": prompt,
            "completion": completion,
            "tok_s": round(24.0 / max(dt, 1e-6), 2),
        })
    os.makedirs("benchmark_results", exist_ok=True)
    with open("benchmark_results/prompt_quality_eval.json", "w") as f:
        json.dump({"model": "checkpoints/imf_nextgen_polytope_lm.imf", "results": results}, f, indent=2)
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
