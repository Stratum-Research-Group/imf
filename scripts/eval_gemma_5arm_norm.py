"""
5-Arm Gemma-4-E2B-it Norm & Factorization Perplexity Experiment.

Evaluates held-out perplexity on the exact same tokenized text (2,121 tokens) across:
  Arm 1: Original HF checkpoint (reference)
  Arm 2: Converted with norms kept (isolates factorization loss)
  Arm 3: Existing .weft (norms dropped, serve_any skips RMSNorm)
  Arm 4: Existing .weft (norms dropped, scale-free RMSNorm applied)
  Arm 5: Converted with norms folded into following linear layers
"""

import sys
import math
import argparse
import torch
import torch.nn.functional as F
from safetensors import safe_open
from transformers import AutoTokenizer, AutoModelForImageTextToText

sys.path.insert(0, "../Weft")
from weft.serve_any import UniversalSubBitModel


HELD_OUT_TEXT = (
    "In 1789, the storming of the Bastille marked a decisive turning point in French history, "
    "transforming a fiscal and constitutional crisis into a broader revolutionary upheaval. "
    "Across Europe, monarchs and parliaments watched as the National Constituent Assembly "
    "abolished feudal privileges and drafted the Declaration of the Rights of Man and of the Citizen. "
    "Meanwhile, in physics and mathematics, the nineteenth century saw the development of "
    "non-Euclidean geometry, Maxwells equations unifying electricity and magnetism, and "
    "the formalization of statistical mechanics by Boltzmann and Gibbs. "
) * 20


def eval_hf_arm(hf_dir: str, input_ids: torch.Tensor) -> float:
    print("[Arm 1] Loading HF reference:", hf_dir)
    model = AutoModelForImageTextToText.from_pretrained(
        hf_dir,
        dtype=torch.bfloat16,
        device_map="cuda",
    )
    model.eval()
    losses = []
    total_tokens = 0
    with torch.no_grad():
        for start in range(0, input_ids.shape[1] - 1, 512):
            chunk = input_ids[:, start:start + 512].to("cuda")
            if chunk.shape[1] < 2:
                continue
            out = model(input_ids=chunk, labels=chunk)
            n_tok = chunk.shape[1] - 1
            losses.append(out.loss.item() * n_tok)
            total_tokens += n_tok
    ppl = math.exp(sum(losses) / total_tokens)
    del model
    torch.cuda.empty_cache()
    print(f"[Arm 1] HF Reference PPL: {ppl:.4f} ({total_tokens} target tokens)")
    return ppl


def _inject_hf_embeddings(model: UniversalSubBitModel, hf_dir: str) -> None:
    """Supply embed_tokens (and lm_head if present) from HF safetensors in memory."""
    sf_path = f"{hf_dir}/model.safetensors"
    with safe_open(sf_path, framework="pt", device="cpu") as f:
        keys = set(f.keys())
        for cand in ("model.language_model.embed_tokens.weight", "model.embed_tokens.weight"):
            if cand in keys:
                emb = f.get_tensor(cand).to(torch.float16)
                model.dense["model.embed_tokens.weight"] = emb
                break
        if "lm_head.weight" in keys:
            model.dense["lm_head.weight"] = f.get_tensor("lm_head.weight").to(torch.float16)


def eval_weft_arm(
    weft_path: str,
    hf_dir: str,
    input_ids: torch.Tensor,
    scale_free_norm: bool = False,
    inject_embeddings: bool = True,
    label: str = "Arm 3",
) -> float:
    print(f"[{label}] Loading WEFT: {weft_path} (scale_free_norm={scale_free_norm})")
    model = UniversalSubBitModel([weft_path]).to("cuda")
    if inject_embeddings and "model.embed_tokens.weight" not in model.dense:
        _inject_hf_embeddings(model, hf_dir)

    if scale_free_norm:
        orig_norm = model._norm
        def _scale_free_norm(x: torch.Tensor, name: str) -> torch.Tensor:
            w = model.get_dense(name)
            if w is None:
                a = model._arch()
                ones = torch.ones(x.shape[-1], device=x.device, dtype=x.dtype)
                return model._rms_norm(x, ones, a["eps"])
            return orig_norm(x, name)
        model._norm = _scale_free_norm

        orig_norm_w = model._norm_w
        def _scale_free_norm_w(x: torch.Tensor, w, eps: float, norm_offset: float) -> torch.Tensor:
            if w is None:
                ones = torch.ones(x.shape[-1], device=x.device, dtype=x.dtype)
                return model._rms_norm(x, ones, eps)
            return orig_norm_w(x, w, eps, norm_offset)
        model._norm_w = _scale_free_norm_w

    model.eval()
    losses = []
    total_tokens = 0
    with torch.no_grad():
        for start in range(0, input_ids.shape[1] - 1, 512):
            chunk = input_ids[:, start:start + 512].to("cuda")
            if chunk.shape[1] < 2:
                continue
            logits = model(chunk)
            if isinstance(logits, tuple):
                logits = logits[0]
            shift_logits = logits[:, :-1, :].contiguous().float()
            shift_labels = chunk[:, 1:].contiguous()
            loss = F.cross_entropy(
                shift_logits.view(-1, shift_logits.size(-1)),
                shift_labels.view(-1),
            )
            n_tok = chunk.shape[1] - 1
            losses.append(loss.item() * n_tok)
            total_tokens += n_tok
    ppl = math.exp(sum(losses) / total_tokens)
    del model
    torch.cuda.empty_cache()
    print(f"[{label}] PPL: {ppl:.4f} ({total_tokens} target tokens)")
    return ppl


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--hf-dir", default="/run/media/akarta/AI/models/gemma-4-E2B-it")
    parser.add_argument("--weft-dropped", default="/run/media/akarta/AI/models/gemma-4-E2B-it-subbit.weft")
    parser.add_argument("--arms", default="3,4", help="Comma-separated arms to run")
    args = parser.parse_args()

    tok = AutoTokenizer.from_pretrained(args.hf_dir)
    enc = tok(HELD_OUT_TEXT, return_tensors="pt")
    input_ids = enc["input_ids"]
    print(f"Tokenized held-out text: {input_ids.shape[1]} tokens")

    arms = {a.strip() for a in args.arms.split(",")}
    if "1" in arms:
        eval_hf_arm(args.hf_dir, input_ids)
    if "3" in arms:
        eval_weft_arm(args.weft_dropped, args.hf_dir, input_ids, scale_free_norm=False, label="Arm 3 (norms dropped, skip RMSNorm)")
    if "4" in arms:
        eval_weft_arm(args.weft_dropped, args.hf_dir, input_ids, scale_free_norm=True, label="Arm 4 (norms dropped, scale-free RMSNorm)")


if __name__ == "__main__":
    main()
