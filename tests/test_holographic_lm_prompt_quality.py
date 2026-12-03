"""
End-to-end tests for HolographicLM:
  1. Forward & autoregressive generation shapes.
  2. Training on an associative prompt-completion task.
  3. Prompt quality comparison: clean vs. 25%-erased vs. distractor-overloaded prompts.
"""

import torch
import torch.nn.functional as F

from imf.models.holographic_lm import HolographicLM


def _make_associative_batch(
    batch_size: int, num_pairs: int, vocab_size: int, device: str
) -> tuple[torch.Tensor, torch.Tensor]:
    """
    Constructs prompts of the form:
      [k_0, v_0, k_1, v_1, ..., k_{P-1}, v_{P-1}, query_k] -> target_v
    where keys are in [0, vocab_size // 2) and values are in [vocab_size // 2, vocab_size).
    """
    half = vocab_size // 2
    keys = torch.stack(
        [torch.randperm(half, device=device)[:num_pairs] for _ in range(batch_size)]
    )
    vals = torch.randint(half, vocab_size, (batch_size, num_pairs), device=device)

    prompt = torch.empty(batch_size, 2 * num_pairs + 1, dtype=torch.long, device=device)
    prompt[:, 0 : 2 * num_pairs : 2] = keys
    prompt[:, 1 : 2 * num_pairs : 2] = vals

    pick = torch.randint(0, num_pairs, (batch_size,), device=device)
    batch_idx = torch.arange(batch_size, device=device)
    prompt[:, -1] = keys[batch_idx, pick]
    targets = vals[batch_idx, pick]
    return prompt, targets


def test_holographic_lm_generate_shape():
    device = "cuda" if torch.cuda.is_available() else "cpu"
    model = HolographicLM(vocab_size=64, dim=96, num_layers=1, num_scales=2).to(device)
    prompt = torch.randint(0, 64, (2, 8), device=device)
    out = model.generate(prompt, max_new_tokens=4)
    assert out.shape == (2, 12)


def test_holographic_lm_training_and_prompt_quality():
    torch.manual_seed(42)
    device = "cuda" if torch.cuda.is_available() else "cpu"
    vocab_size = 32
    model = HolographicLM(vocab_size=vocab_size, dim=96, num_layers=2, num_scales=2).to(device)
    opt = torch.optim.AdamW(model.parameters(), lr=5e-3)

    model.train()
    for _ in range(200):
        prompt, targets = _make_associative_batch(32, num_pairs=3, vocab_size=vocab_size, device=device)
        logits = model(prompt)[:, -1, :]
        loss = F.cross_entropy(logits, targets)
        opt.zero_grad()
        loss.backward()
        opt.step()

    model.eval()
    with torch.no_grad():
        eval_prompt, eval_targets = _make_associative_batch(64, num_pairs=3, vocab_size=vocab_size, device=device)

        # 1. Clean structured prompt
        clean_acc = (model(eval_prompt)[:, -1, :].argmax(dim=-1) == eval_targets).float().mean().item()

        # 2. Partial/erased prompt (drop 1 non-query context token -> ~17% of context)
        erased_mask = torch.ones_like(eval_prompt, dtype=torch.float32)
        erased_mask[:, 0] = 0.0
        erased_acc = (
            model(eval_prompt, prompt_mask=erased_mask)[:, -1, :].argmax(dim=-1) == eval_targets
        ).float().mean().item()

        # 3. Overloaded/distractor prompt (prepend 12 random distractor tokens)
        distractors = torch.randint(0, vocab_size, (64, 12), device=device)
        overloaded_prompt = torch.cat([distractors, eval_prompt], dim=1)
        overloaded_acc = (
            model(overloaded_prompt)[:, -1, :].argmax(dim=-1) == eval_targets
        ).float().mean().item()

    print(f"\n[Prompt Quality] clean={clean_acc:.3f}, erased={erased_acc:.3f}, overloaded={overloaded_acc:.3f}")
    # Random baseline over 16 value tokens is 0.0625.
    assert clean_acc > 0.30
    # Dropping a context token degrades recall gracefully (holographic resilience).
    assert erased_acc >= clean_acc - 0.10
    # Prepending 12 random distractor tokens increases HRR superposition crosstalk.
    assert clean_acc > overloaded_acc
