"""
Unit tests for HolographicByteBPETokenizer.
Verifies lossless UTF-8 round-trip, whitespace/newline preservation,
subword compression ratio, and JSON save/load parity.
"""

from pathlib import Path

from imf.holographic_tokenizer import HolographicByteBPETokenizer


def test_byte_bpe_lossless_round_trip_and_compression(tmp_path: Path):
    corpus = (
        "### Instruction:\nWhat are the three primary colors?\n"
        "### Response:\nThe three primary colors are red, blue, and yellow.\n\n"
    ) * 20

    tok = HolographicByteBPETokenizer()
    tok.train(corpus, target_vocab_size=340, min_freq=2)
    assert tok.vocab_size <= 340
    assert tok.vocab_size > 260

    sample = "### Instruction:\nWhat are the three primary colors? 🚀\n### Response:\n"
    ids = tok.encode(sample, add_bos=True, add_eos=True)
    assert ids[0] == tok.bos_id and ids[-1] == tok.eos_id
    # Subword compression: significantly fewer tokens than raw UTF-8 bytes
    assert len(ids) < len(sample.encode("utf-8"))

    decoded = tok.decode(ids, skip_special_tokens=True)
    assert decoded == sample

    save_path = tmp_path / "tok.json"
    tok.save(save_path)
    loaded = HolographicByteBPETokenizer.load(save_path)
    assert loaded.vocab_size == tok.vocab_size
    assert loaded.encode(sample) == tok.encode(sample)
    assert loaded.decode(loaded.encode(sample)) == sample
