import os
import subprocess
import sys
from pathlib import Path

import pytest
import torch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts" / "training"))

from imf.mor_weft_bridge import (
    convert_mor_pt_to_weft,
    export_mor_pt_to_imf,
    load_mor_from_imf,
    load_mor_from_weft,
)
from imf.weft_to_imf_converter import convert_weft_to_imf


def test_mor_pt_imf_weft_roundtrip_all_flags(tmp_path):
    from train_imf_corpus import IMFMultiHeadLM

    torch.manual_seed(123)
    model = IMFMultiHeadLM(
        vocab_size=48, d_model=64, num_heads=4, n_layers=2, mor_recursions=3,
        per_token_gamma=True, erase=True, cross_layer_kv=True,
        causal_conv=True, conv_kernel_size=4, swiglu=True, rmsnorm=True,
        qk_norm=True, recursion_embed=True, layerscale_init=0.1,
        tie_embeddings=True, rope=True, out_gate=True, v_residual=True,
        wy_chunked=True, decoupled_write=True,
    ).eval()

    pt_path = tmp_path / "mor.pt"
    imf_path = tmp_path / "mor.imf"
    weft_path = tmp_path / "mor.weft"
    imf_fact_path = tmp_path / "mor_factorized.imf"

    chars = "".join(chr(48 + i) for i in range(48))
    torch.save({
        "model_state": model.state_dict(),
        "vocab_size": 48, "d_model": 64, "num_heads": 4, "n_layers": 2,
        "preset": "decayotton_orthoplex",
        "per_token_gamma": True, "erase": True, "mor_recursions": 3,
        "cross_layer_kv": True, "causal_conv": True, "conv_kernel_size": 4,
        "swiglu": True, "rmsnorm": True, "qk_norm": True,
        "recursion_embed": True, "layerscale_init": 0.1, "tie_embeddings": True,
        "rope": True, "out_gate": True, "v_residual": True,
        "wy_chunked": True, "decoupled_write": True,
        "val_ppl": 7.44, "train_loss": 1.01,
        "tokenizer_meta": {"tokenizer_type": "char", "chars": chars},
    }, pt_path)

    # 1. .pt -> .imf (FP32 exact check)
    export_mor_pt_to_imf(pt_path, imf_path, tensor_dtype=torch.float32)
    m_imf, cfg_imf = load_mor_from_imf(imf_path)
    m_imf.eval()
    assert cfg_imf["qk_norm"] is True and cfg_imf["v_residual"] is True and cfg_imf["decoupled_write"] is True
    assert m_imf.head.weight is m_imf.tok_embed.weight

    idx = torch.randint(0, 48, (2, 16))
    with torch.no_grad():
        y_orig = model(idx)
        y_imf = m_imf(idx)
    assert torch.allclose(y_orig, y_imf, atol=1e-5, rtol=1e-5)

    # 2. .pt -> .weft -> reconstructed & factorized .imf -> IMFMultiHeadLM
    from imf.weft_to_imf_converter import _load_weft_format_module

    try:
        _load_weft_format_module()
    except ImportError:
        pytest.skip("WEFT framework not found or IMF_WEFT_PATH not configured")

    ns, nd = convert_mor_pt_to_weft(pt_path, weft_path, rank=64, num_paths=3, min_2d_dim=32)
    assert ns > 0 and nd > 0
    m_weft, cfg_weft = load_mor_from_weft(weft_path)
    m_weft.eval()
    assert cfg_weft["tokenizer_meta"]["chars"] == chars

    convert_weft_to_imf(str(weft_path), str(imf_fact_path), mode="factorized")
    m_fact, _ = load_mor_from_imf(imf_fact_path)
    m_fact.eval()
    with torch.no_grad():
        y_weft = m_weft(idx)
        y_fact = m_fact(idx)
        cos = torch.nn.functional.cosine_similarity(y_orig.reshape(-1, 48), y_weft.reshape(-1, 48), dim=-1).mean().item()
    assert torch.allclose(y_weft, y_fact, atol=1e-3, rtol=1e-3)
    assert cos > 0.90

    # 3. Direct chat_imf.py execution from .weft container with --state_quant fp8
    res = subprocess.run(
        [sys.executable, "chat_imf.py", "--checkpoint", str(weft_path), "--prompt", "012", "--max_tokens", "5", "--state_quant", "fp8"],
        env={**os.environ, "PYTHONPATH": "scripts/training"},
        capture_output=True, text=True, timeout=30,
    )
    assert res.returncode == 0, res.stderr
