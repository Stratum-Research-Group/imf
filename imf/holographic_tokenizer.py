"""
Lossless Byte-Level BPE Tokenizer for HolographicLMv2.

Base vocabulary:
  - 0..3:   <pad>, <unk>, <bos>, <eos>
  - 4..259: raw byte tokens (0x00..0xFF), guaranteeing zero <unk> on any UTF-8 input
  - 260..:  learned BPE subword merges preserving whitespace, newlines, and punctuation
"""

from collections import Counter
import json
import re
from pathlib import Path


_PRETOKENIZE_RE = re.compile(r"[^\r\n\s]+|\r?\n|\s+")


class HolographicByteBPETokenizer:
    """Fast, lossless byte-level BPE tokenizer with JSON serialization."""

    SPECIAL_TOKENS = ["<pad>", "<unk>", "<bos>", "<eos>"]

    def __init__(
        self,
        merges: list[tuple[int, int]] | None = None,
        vocab_size: int | None = None,
    ):
        self.num_special = len(self.SPECIAL_TOKENS)
        self.pad_id = 0
        self.unk_id = 1
        self.bos_id = 2
        self.eos_id = 3

        self.merges: list[tuple[int, int]] = []
        self.merge_ranks: dict[tuple[int, int], int] = {}
        # token_id -> raw bytes
        self.id_to_bytes: dict[int, bytes] = {
            self.num_special + b: bytes([b]) for b in range(256)
        }

        if merges:
            for pair in merges:
                self._register_merge(tuple(pair))

        if vocab_size is not None and len(self.id_to_bytes) + self.num_special != vocab_size:
            # Allow loading checkpoints cleanly even if vocab_size metadata is passed
            pass

    @property
    def vocab_size(self) -> int:
        return self.num_special + len(self.id_to_bytes)

    def _register_merge(self, pair: tuple[int, int]) -> int:
        new_id = self.vocab_size
        self.merges.append(pair)
        self.merge_ranks[pair] = len(self.merges) - 1
        self.id_to_bytes[new_id] = self.id_to_bytes[pair[0]] + self.id_to_bytes[pair[1]]
        return new_id

    @staticmethod
    def _apply_merge(seq: tuple[int, ...], pair: tuple[int, int], new_id: int) -> tuple[int, ...]:
        a, b = pair
        out = []
        i = 0
        n = len(seq)
        while i < n:
            if i < n - 1 and seq[i] == a and seq[i + 1] == b:
                out.append(new_id)
                i += 2
            else:
                out.append(seq[i])
                i += 1
        return tuple(out)

    def train(self, text: str, target_vocab_size: int = 1024, min_freq: int = 2) -> None:
        if target_vocab_size < self.num_special + 256:
            raise ValueError(f"target_vocab_size must be >= {self.num_special + 256}")

        # Reset merges
        self.merges = []
        self.merge_ranks = {}
        self.id_to_bytes = {self.num_special + b: bytes([b]) for b in range(256)}

        # Pre-tokenize into chunks preserving spaces and newlines, then count unique byte tuples
        chunks = _PRETOKENIZE_RE.findall(text)
        word_freqs: dict[tuple[int, ...], int] = Counter(
            tuple(self.num_special + b for b in chunk.encode("utf-8"))
            for chunk in chunks
        )

        num_merges = target_vocab_size - (self.num_special + 256)
        for _ in range(num_merges):
            pair_counts: Counter[tuple[int, int]] = Counter()
            for seq, freq in word_freqs.items():
                if len(seq) < 2:
                    continue
                for i in range(len(seq) - 1):
                    pair_counts[(seq[i], seq[i + 1])] += freq

            if not pair_counts:
                break
            best_pair, best_freq = pair_counts.most_common(1)[0]
            if best_freq < min_freq:
                break

            new_id = self._register_merge(best_pair)
            new_word_freqs: dict[tuple[int, ...], int] = {}
            for seq, freq in word_freqs.items():
                merged = self._apply_merge(seq, best_pair, new_id)
                new_word_freqs[merged] = new_word_freqs.get(merged, 0) + freq
            word_freqs = new_word_freqs

    def _encode_chunk(self, chunk_bytes: bytes) -> list[int]:
        ids = [self.num_special + b for b in chunk_bytes]
        if len(ids) < 2 or not self.merge_ranks:
            return ids

        while len(ids) >= 2:
            best_rank = None
            best_pair = None
            for i in range(len(ids) - 1):
                pair = (ids[i], ids[i + 1])
                rank = self.merge_ranks.get(pair)
                if rank is not None and (best_rank is None or rank < best_rank):
                    best_rank = rank
                    best_pair = pair
            if best_pair is None:
                break
            new_id = self.num_special + 256 + best_rank
            ids = list(self._apply_merge(tuple(ids), best_pair, new_id))
        return ids

    def encode(self, text: str, add_bos: bool = False, add_eos: bool = False) -> list[int]:
        ids: list[int] = [self.bos_id] if add_bos else []
        for chunk in _PRETOKENIZE_RE.findall(text):
            ids.extend(self._encode_chunk(chunk.encode("utf-8")))
        if add_eos:
            ids.append(self.eos_id)
        return ids

    def decode(self, ids: list[int], skip_special_tokens: bool = True) -> str:
        buf = bytearray()
        for tid in ids:
            if tid < self.num_special:
                if not skip_special_tokens:
                    buf.extend(self.SPECIAL_TOKENS[tid].encode("utf-8"))
                continue
            tok_bytes = self.id_to_bytes.get(tid)
            if tok_bytes is not None:
                buf.extend(tok_bytes)
        return bytes(buf).decode("utf-8", errors="replace")

    def save(self, path: str | Path) -> None:
        p = Path(path)
        p.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "vocab_size": self.vocab_size,
            "merges": [[a, b] for a, b in self.merges],
        }
        p.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    @classmethod
    def load(cls, path: str | Path) -> "HolographicByteBPETokenizer":
        payload = json.loads(Path(path).read_text(encoding="utf-8"))
        merges = [tuple(m) for m in payload["merges"]]
        return cls(merges=merges, vocab_size=payload.get("vocab_size"))
