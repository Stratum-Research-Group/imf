import inspect
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest
import torch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts" / "training"))
import train_imf_corpus as tic  # noqa: E402

DEV = "cuda" if torch.cuda.is_available() else "cpu"
KW = dict(vocab_size=40, d_model=32, num_heads=4, n_layers=2, preset="tetrahedron")


def _lm(**flags):
    torch.manual_seed(0)
    return tic.IMFMultiHeadLM(**KW, **flags).to(DEV)


def test_model_class_defaults_are_unchanged_constant_gamma():
    m = _lm()
    assert not any("gamma_head" in k or "beta_head" in k for k in m.state_dict())


def test_training_script_turns_per_token_gamma_on_by_default_and_erase_off():
    sig = inspect.signature(tic.run_benchmark)
    assert sig.parameters["per_token_gamma"].default is True
    assert sig.parameters["erase"].default is False


@pytest.mark.parametrize("flags,expect", [
    ({"per_token_gamma": True}, ("gamma_head",)),
    ({"per_token_gamma": True, "erase": True}, ("gamma_head", "beta_head")),
])
def test_flagged_model_trains_and_streaming_equals_full_forward(flags, expect):
    m = _lm(**flags)
    keys = list(m.state_dict())
    for e in expect:
        assert any(e in k for k in keys)
    idx = torch.randint(0, 40, (2, 12), device=DEV)
    logits = m(idx)
    assert logits.shape == (2, 12, 40) and torch.isfinite(logits).all()
    logits.sum().backward()
    assert all(p.grad is not None for p in m.parameters())
    with torch.no_grad():
        states = m.init_streaming_states(2, torch.device(DEV))
        outs = []
        for t in range(12):
            lt, states = m.generate_step(idx[:, t], states)
            outs.append(lt)
        assert torch.allclose(torch.stack(outs, 1), m(idx), atol=1e-4, rtol=1e-4)


def test_checkpoint_round_trip_uses_saved_flags_like_chat_imf():
    flags = {"per_token_gamma": True, "erase": True}
    src = _lm(**flags)
    ckpt = {"model_state": src.state_dict(), **flags}
    dst = tic.IMFMultiHeadLM(**KW, per_token_gamma=ckpt.get("per_token_gamma", False),
                             erase=ckpt.get("erase", False)).to(DEV)
    dst.load_state_dict(ckpt["model_state"])
    idx = torch.randint(0, 40, (1, 8), device=DEV)
    assert torch.allclose(src(idx), dst(idx))
    old = _lm()
    legacy = {"model_state": old.state_dict()}
    tic.IMFMultiHeadLM(**KW, per_token_gamma=legacy.get("per_token_gamma", False),
                       erase=legacy.get("erase", False)).to(DEV).load_state_dict(legacy["model_state"])
    with pytest.raises(RuntimeError):
        _lm().load_state_dict(src.state_dict())


def test_chat_imf_routes_n_layers_6_multihead_ckpt(tmp_path):
    from train_imf_corpus import IMFMultiHeadLM
    ckpt_path = tmp_path / "mh_6l.pt"
    model = IMFMultiHeadLM(vocab_size=32, d_model=64, num_heads=4, n_layers=6, per_token_gamma=True, erase=True)
    torch.save({
        "model_state": model.state_dict(),
        "vocab_size": 32,
        "d_model": 64,
        "num_heads": 4,
        "n_layers": 6,
        "preset": "decayotton_orthoplex",
        "per_token_gamma": True,
        "erase": True,
        "tokenizer_meta": {"chars": "".join(chr(65 + i) for i in range(32))},
    }, ckpt_path)
    res = subprocess.run(
        [sys.executable, "chat_imf.py", "--checkpoint", str(ckpt_path), "--prompt", "A", "--max_tokens", "4", "--int8_state"],
        env={**os.environ, "PYTHONPATH": "scripts/training"},
        capture_output=True, text=True, timeout=30,
    )
    assert res.returncode == 0, res.stderr
    assert "Graph break" not in res.stderr


def test_train_imf_corpus_grad_ckpt_and_bf16_flags():
    from train_imf_corpus import IMFMultiHeadLM
    m = IMFMultiHeadLM(vocab_size=32, d_model=64, num_heads=4, n_layers=2, per_token_gamma=True, erase=True, grad_ckpt=True)
    x = torch.randint(0, 32, (2, 16))
    out = m(x)
    assert out.shape == (2, 16, 32)
    out.sum().backward()


def test_train_imf_corpus_save_json_and_seed(tmp_path):
    from train_imf_corpus import run_benchmark
    data_file = tmp_path / "tiny.txt"
    data_file.write_text("hello world " * 200, encoding="utf-8")
    out_json = tmp_path / "summary.json"
    run_benchmark(
        train_steps=2, data_path=str(data_file), d_model=32, num_heads=4, n_layers=1,
        per_token_gamma=True, erase=True, save_json=str(out_json), seed=123,
    )
    assert out_json.exists()
    data = json.loads(out_json.read_text())
    assert len(data) == 2
    for v in data.values():
        assert {"params", "final_train_loss", "val_loss", "val_ppl", "ms_per_step"} <= set(v.keys())


def test_train_imf_corpus_mor_recursions():
    from train_imf_corpus import IMFMultiHeadLM
    m = IMFMultiHeadLM(vocab_size=32, d_model=64, num_heads=4, n_layers=1, per_token_gamma=True, erase=True, mor_recursions=3)
    x = torch.randint(0, 32, (2, 16))
    out = m(x)
    assert out.shape == (2, 16, 32)
    out.sum().backward()
    assert m.mor_routers is not None and len(m.mor_routers) == 2


def test_train_imf_corpus_mor_generate_step():
    from train_imf_corpus import IMFMultiHeadLM
    m = IMFMultiHeadLM(vocab_size=32, d_model=64, num_heads=4, n_layers=2, per_token_gamma=True, erase=True, mor_recursions=3).eval()
    states = m.init_streaming_states(2, torch.device("cpu"))
    tok = torch.randint(0, 32, (2,))
    with torch.no_grad():
        logits, next_states = m.generate_step(tok, states, int8_state=True)
    assert logits.shape == (2, 32)
    assert len(next_states) == 3 and len(next_states[0]) == 2


def test_train_imf_corpus_cross_layer_kv_and_early_exit():
    from train_imf_corpus import IMFMultiHeadLM
    m = IMFMultiHeadLM(
        vocab_size=32, d_model=64, num_heads=4, n_layers=2,
        per_token_gamma=True, erase=True, mor_recursions=3, cross_layer_kv=True,
    ).eval()
    x = torch.randint(0, 32, (2, 16))
    logits, h = m(x, return_hidden=True)
    assert logits.shape == (2, 16, 32) and h.shape == (2, 16, 64)
    assert len(m.last_gate_means) == 2
    logits.sum().backward()
    assert m.cross_kv_mix is not None and m.cross_kv_mix.grad is not None
    states = m.init_streaming_states(1, torch.device("cpu"))
    tok = torch.randint(0, 32, (1,))
    with torch.no_grad():
        l_step, next_st = m.generate_step(tok, states, int8_state=True, mor_exit_thresh=1.0)
    assert l_step.shape == (1, 32) and len(next_st) == 3
    assert m.last_early_exits > 0


def test_chat_imf_loads_vocab_only_char_ckpt(tmp_path):
    from train_imf_corpus import IMFMultiHeadLM
    ckpt_path = tmp_path / "mh_vocab.pt"
    model = IMFMultiHeadLM(
        vocab_size=32, d_model=64, num_heads=4, n_layers=2,
        per_token_gamma=True, erase=True, mor_recursions=3, cross_layer_kv=True,
    )
    torch.save({
        "model_state": model.state_dict(),
        "vocab_size": 32,
        "d_model": 64,
        "num_heads": 4,
        "n_layers": 2,
        "preset": "decayotton_orthoplex",
        "per_token_gamma": True,
        "erase": True,
        "mor_recursions": 3,
        "tokenizer_meta": {"vocab": {chr(65 + i): i for i in range(32)}, "merges": None},
    }, ckpt_path)
    res = subprocess.run(
        [sys.executable, "chat_imf.py", "--checkpoint", str(ckpt_path), "--prompt", "A", "--max_tokens", "6", "--int8_state", "--mor_exit_thresh", "0.1"],
        env={**os.environ, "PYTHONPATH": "scripts/training"},
        capture_output=True, text=True, timeout=30,
    )
    assert res.returncode == 0, res.stderr


def test_train_imf_corpus_mor_gate_reg(tmp_path):
    from train_imf_corpus import run_benchmark
    data_file = tmp_path / "tiny.txt"
    data_file.write_text("hello world " * 200, encoding="utf-8")
    out_json = tmp_path / "gate_reg.json"
    run_benchmark(
        train_steps=2, data_path=str(data_file), d_model=32, num_heads=4, n_layers=1,
        per_token_gamma=True, erase=True, mor_recursions=3, mor_gate_reg=0.05,
        save_json=str(out_json),
    )
    assert out_json.exists()


def test_chat_imf_compile_and_mor_exit(tmp_path):
    from train_imf_corpus import IMFMultiHeadLM
    ckpt_path = tmp_path / "mh_compile.pt"
    model = IMFMultiHeadLM(
        vocab_size=32, d_model=64, num_heads=4, n_layers=2,
        per_token_gamma=True, erase=True, mor_recursions=3, cross_layer_kv=True,
    )
    torch.save({
        "model_state": model.state_dict(),
        "vocab_size": 32,
        "d_model": 64,
        "num_heads": 4,
        "n_layers": 2,
        "preset": "decayotton_orthoplex",
        "per_token_gamma": True,
        "erase": True,
        "mor_recursions": 3,
        "tokenizer_meta": {"vocab": {chr(65 + i): i for i in range(32)}, "merges": None},
    }, ckpt_path)
    res = subprocess.run(
        [sys.executable, "chat_imf.py", "--checkpoint", str(ckpt_path), "--prompt", "A", "--max_tokens", "4", "--compile", "--int8_state", "--mor_exit_thresh", "0.1"],
        env={**os.environ, "PYTHONPATH": "scripts/training"},
        capture_output=True, text=True, timeout=60,
    )
    assert res.returncode == 0, res.stderr
    assert "Graph break" not in res.stderr


def test_train_imf_corpus_lr_and_spectral_monitor(tmp_path):
    from train_imf_corpus import run_benchmark
    data_file = tmp_path / "tiny.txt"
    data_file.write_text("hello world " * 200, encoding="utf-8")
    out_json = tmp_path / "lr_spec.json"
    run_benchmark(
        train_steps=2, data_path=str(data_file), d_model=32, num_heads=4, n_layers=1,
        per_token_gamma=True, erase=True, lr=3e-4, warmup_steps=1, spectral_monitor=True,
        save_json=str(out_json),
    )
    assert out_json.exists()
    data = json.loads(out_json.read_text())
    imf_entry = [v for k, v in data.items() if "IMF" in k][0]
    assert "spectral_monitor" in imf_entry
    assert isinstance(imf_entry.get("spectral_collapsed"), bool)


def test_train_imf_corpus_causal_conv_swiglu_rmsnorm():
    from train_imf_corpus import IMFMultiHeadLM
    m = IMFMultiHeadLM(
        vocab_size=32, d_model=64, num_heads=4, n_layers=2,
        per_token_gamma=True, erase=True, mor_recursions=2,
        causal_conv=True, swiglu=True, rmsnorm=True,
    )
    x = torch.randint(0, 32, (2, 16))
    out = m(x)
    assert out.shape == (2, 16, 32)
    out.sum().backward()
    m.eval()
    st = m.init_streaming_states(1, torch.device("cpu"))
    with torch.no_grad():
        logits, _ = m.generate_step(torch.randint(0, 32, (1,)), st)
    assert logits.shape == (1, 32)


def test_train_imf_corpus_qknorm_rec_layerscale_convk_untie():
    from train_imf_corpus import IMFMultiHeadLM
    m = IMFMultiHeadLM(
        vocab_size=32, d_model=64, num_heads=4, n_layers=2,
        per_token_gamma=True, erase=True, mor_recursions=3,
        causal_conv=True, swiglu=True, rmsnorm=True,
        qk_norm=True, conv_kernel_size=8, layerscale_init=0.1,
        recursion_embed=True, tie_embeddings=False,
    )
    assert m.head.weight is not m.tok_embed.weight
    assert m.rec_embed is not None and m.rec_embed.num_embeddings == 3
    x = torch.randint(0, 32, (2, 16))
    out = m(x)
    assert out.shape == (2, 16, 32)
    out.sum().backward()
    m.eval()
    st = m.init_streaming_states(1, torch.device("cpu"))
    with torch.no_grad():
        logits, _ = m.generate_step(torch.randint(0, 32, (1,)), st)
    assert logits.shape == (1, 32)


def test_train_imf_corpus_mor_exit_thresh_forward():
    from train_imf_corpus import IMFMultiHeadLM
    m = IMFMultiHeadLM(
        vocab_size=32, d_model=64, num_heads=4, n_layers=1,
        per_token_gamma=True, erase=True, mor_recursions=3,
    )
    x = torch.randint(0, 32, (2, 16))
    out = m(x, mor_exit_thresh=1.0)
    assert out.shape == (2, 16, 32)
    assert m.last_early_exits >= 1


def test_chat_imf_loads_full_mor_flags(tmp_path):
    from train_imf_corpus import IMFMultiHeadLM
    ckpt_path = tmp_path / "mor_full.pt"
    model = IMFMultiHeadLM(
        vocab_size=32, d_model=64, num_heads=4, n_layers=2,
        per_token_gamma=True, erase=True, mor_recursions=2,
        cross_layer_kv=True, causal_conv=True, conv_kernel_size=4,
        swiglu=True, rmsnorm=True, qk_norm=True,
        recursion_embed=True, layerscale_init=0.1, tie_embeddings=False,
    )
    torch.save({
        "model_state": model.state_dict(),
        "vocab_size": 32, "d_model": 64, "num_heads": 4, "n_layers": 2,
        "preset": "decayotton_orthoplex",
        "per_token_gamma": True, "erase": True, "mor_recursions": 2,
        "cross_layer_kv": True, "causal_conv": True, "conv_kernel_size": 4,
        "swiglu": True, "rmsnorm": True, "qk_norm": True,
        "recursion_embed": True, "layerscale_init": 0.1, "tie_embeddings": False,
        "tokenizer_meta": {"chars": "".join(chr(65 + i) for i in range(32))},
    }, ckpt_path)
    res = subprocess.run(
        [sys.executable, "chat_imf.py", "--checkpoint", str(ckpt_path), "--prompt", "A", "--max_tokens", "4", "--top_p", "0.85"],
        env={**os.environ, "PYTHONPATH": "scripts/training"},
        capture_output=True, text=True, timeout=30,
    )
    assert res.returncode == 0, res.stderr


def test_cram_energy_halt_and_int8_safetensors(tmp_path):
    from imf.holographic_entanglement_pipeline import cram_energy_halt
    h0 = torch.zeros(2, 4, 16)
    h1 = torch.full((2, 4, 16), 1e-4)
    halted, delta = cram_energy_halt(h0, h1, eps=1e-3)
    assert halted.shape == (2, 4) and bool(halted.all())
    assert delta.shape == (2, 4)

    from train_imf_corpus import run_benchmark, IMFMultiHeadLM
    data_file = tmp_path / "tiny.txt"
    data_file.write_text("hello world " * 200, encoding="utf-8")
    st_path = tmp_path / "weights.safetensors"
    ckpt_path = tmp_path / "ckpt.pt"
    run_benchmark(
        train_steps=1, data_path=str(data_file), d_model=32, num_heads=4, n_layers=1,
        per_token_gamma=True, erase=True, save_checkpoint=str(ckpt_path),
        save_safetensors=str(st_path), quantize_export="int8",
    )
    assert st_path.exists()
    from safetensors.torch import load_file
    loaded = load_file(str(st_path))
    assert any(k.endswith(".__scale__") for k in loaded.keys())

    m = IMFMultiHeadLM(vocab_size=32, d_model=64, num_heads=4, n_layers=1, per_token_gamma=True, erase=True, mor_recursions=3)
    out = m(torch.randint(0, 32, (2, 8)), cram_halt_eps=1e6)
    assert out.shape == (2, 8, 32)
    assert m.last_early_exits >= 1


def test_int4_safetensors_muon_and_grad_ckpt_cram(tmp_path):
    from train_imf_corpus import run_benchmark, IMFMultiHeadLM
    data_file = tmp_path / "tiny.txt"
    data_file.write_text("hello world " * 200, encoding="utf-8")
    st_path = tmp_path / "weights_int4.safetensors"
    ckpt_path = tmp_path / "ckpt_int4.pt"
    run_benchmark(
        train_steps=1, data_path=str(data_file), d_model=32, num_heads=4, n_layers=1,
        per_token_gamma=True, erase=True, save_checkpoint=str(ckpt_path),
        save_safetensors=str(st_path), quantize_export="int4", optimizer="muon",
    )
    assert st_path.exists()
    from safetensors.torch import load_file
    loaded = load_file(str(st_path))
    assert any(k.endswith(".__shape__") for k in loaded.keys())
    assert any(k.endswith(".__group_size__") for k in loaded.keys())
    # Vocab/head matrices stay in int8 (no .__shape__), internal 2D linears are packed int4
    assert "tok_embed.weight.__scale__" in loaded and "tok_embed.weight.__shape__" not in loaded
    ckpt = torch.load(ckpt_path, map_location="cpu", weights_only=False)
    for k, v in loaded.items():
        if k.endswith((".__scale__", ".__shape__", ".__group_size__")):
            continue
        if f"{k}.__shape__" in loaded:
            shape = tuple(int(x) for x in loaded[f"{k}.__shape__"].tolist())
            gs = int(loaded[f"{k}.__group_size__"][0].item())
            hi = ((v >> 4) & 0x0F).to(torch.int8) - 8
            lo = (v & 0x0F).to(torch.int8) - 8
            deq = (torch.stack([hi, lo], dim=-1).reshape(-1).view(-1, gs).float() * loaded[f"{k}.__scale__"].unsqueeze(1)).reshape(-1)
            numel = ckpt["model_state"][k].numel()
            max_scale = float(loaded[f"{k}.__scale__"].max().item())
            assert torch.allclose(deq[:numel].reshape(shape), ckpt["model_state"][k].float(), atol=0.51 * max_scale + 1e-5)

    m = IMFMultiHeadLM(vocab_size=32, d_model=64, num_heads=4, n_layers=1,
                       per_token_gamma=True, erase=True, mor_recursions=3, grad_ckpt=True)
    m.train()
    out = m(torch.randint(0, 32, (2, 8)), cram_halt_eps=1e6)
    out.sum().backward()
    assert m.last_early_exits >= 1


def test_rope_and_mtp_steps(tmp_path):
    from train_imf_corpus import run_benchmark, IMFMultiHeadLM
    m = IMFMultiHeadLM(
        vocab_size=32, d_model=64, num_heads=4, n_layers=1,
        per_token_gamma=True, erase=True, rope=True, mtp_steps=2,
    )
    x = torch.randint(0, 32, (2, 16))
    logits, h = m(x, return_hidden=True)
    assert logits.shape == (2, 16, 32) and h.shape == (2, 16, 64)
    m.eval()
    st = m.init_streaming_states(1, torch.device("cpu"))
    with torch.no_grad():
        step_logits, _ = m.generate_step(torch.randint(0, 32, (1,)), st)
    assert step_logits.shape == (1, 32)

    data_file = tmp_path / "tiny.txt"
    data_file.write_text("hello world " * 200, encoding="utf-8")
    run_benchmark(
        train_steps=2, data_path=str(data_file), d_model=32, num_heads=4, n_layers=2,
        per_token_gamma=True, erase=True, rope=True, mtp_steps=2, optimizer="muon",
        out_gate=True, v_residual=True,
    )


def test_int4_linear_and_active_gather_scatter():
    from imf.int4_linear import Int4Linear
    lin = torch.nn.Linear(64, 32, bias=True)
    q_lin = Int4Linear.from_linear(lin, group_size=32)
    x = torch.randn(2, 8, 64)
    y_ref = lin(x)
    y_q = q_lin(x)
    assert y_q.shape == y_ref.shape
    assert torch.allclose(y_q, y_ref, atol=0.35)


def test_bpe_cache_keyed_by_vocab_and_corpus(tmp_path):
    from train_imf_corpus import load_dataset
    sample = ("def alpha_beta(x_val, y_val):\n    return x_val * y_val + 42\n" * 120)
    corpus = tmp_path / "sample_code.txt"
    corpus.write_text(sample, encoding="utf-8")

    tok40, _, _ = load_dataset(use_bpe=True, target_vocab_size=40, data_path=str(corpus), bpe_type="word")
    tok55, _, _ = load_dataset(use_bpe=True, target_vocab_size=55, data_path=str(corpus), bpe_type="word")
    assert tok40.vocab_size == 40
    assert tok55.vocab_size == 55
    # Streaming single-token decode with strip=False preserves spaces from </w>
    ids = tok55.encode("alpha_beta return")
    streamed = "".join(tok55.decode([i], strip=False) for i in ids)
    assert "alpha_beta " in streamed

    tok_code, _, _ = load_dataset(use_bpe=True, target_vocab_size=410, data_path=str(corpus), bpe_type="code")
    snippet = "def alpha_beta(x_val):\n    return x_val\n"
    assert tok_code.decode(tok_code.encode(snippet)) == snippet


def test_forward_vs_generate_step_parity_all_flags():
    from train_imf_corpus import IMFMultiHeadLM
    torch.manual_seed(7)
    m = IMFMultiHeadLM(
        vocab_size=32, d_model=64, num_heads=4, n_layers=2, mor_recursions=3,
        per_token_gamma=True, erase=True, cross_layer_kv=True,
        causal_conv=True, swiglu=True, rmsnorm=True, qk_norm=True,
        recursion_embed=True, layerscale_init=0.1, out_gate=True, v_residual=True,
    )
    idx = torch.randint(0, 32, (2, 12))
    out = m(idx)
    out.sum().backward()
    assert m.v_res_alpha is not None and m.v_res_alpha.grad is not None
    assert float(m.v_res_alpha.grad.abs().sum().item()) > 0.0

    m.eval()
    with torch.no_grad():
        logits_fwd = m(idx[:1])
        st = m.init_streaming_states(1, torch.device("cpu"))
        steps = []
        for t in range(idx.size(1)):
            lg, st = m.generate_step(idx[:1, t], st)
            steps.append(lg)
        logits_step = torch.stack(steps, dim=1)
    assert torch.allclose(logits_fwd, logits_step, atol=1e-4, rtol=1e-4)


def test_compile_preserves_imf_metrics_and_clean_state_dict(tmp_path):
    from train_imf_corpus import run_benchmark
    data_file = tmp_path / "tiny_compile.txt"
    data_file.write_text("theorem simp_add (a b : Nat) : a + b = b + a := by omega\n" * 80, encoding="utf-8")
    ckpt_path = tmp_path / "compiled.pt"
    st_path = tmp_path / "compiled_int4.safetensors"
    out_json = tmp_path / "compiled.json"
    run_benchmark(
        train_steps=2, data_path=str(data_file), d_model=64, num_heads=4, n_layers=2,
        per_token_gamma=True, erase=True, mor_recursions=2, rmsnorm=True, qk_norm=True,
        v_residual=True, use_compile=True, save_checkpoint=str(ckpt_path),
        save_safetensors=str(st_path), quantize_export="int4", save_json=str(out_json),
    )
    ckpt = torch.load(ckpt_path, map_location="cpu", weights_only=False)
    assert not any(k.startswith("_orig_mod.") for k in ckpt["model_state"].keys())
    assert ckpt["tokenizer_meta"]["chars"] is not None
    summary = json.loads(out_json.read_text())
    imf_entry = [v for k, v in summary.items() if "IMF" in k][0]
    assert "pca_effective_rank" in imf_entry
    assert "mor_gate_means" in imf_entry

    res = subprocess.run(
        [
            sys.executable, "chat_imf.py",
            "--checkpoint", str(ckpt_path),
            "--safetensors", str(st_path),
            "--int4_weights", "--top_p", "0.9", "--rep_penalty", "1.1",
            "--prompt", "theorem ", "--max_tokens", "6",
        ],
        env={**os.environ, "PYTHONPATH": "scripts/training"},
        capture_output=True, text=True, timeout=30,
    )
    assert res.returncode == 0, res.stderr
