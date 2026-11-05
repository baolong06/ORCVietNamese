"""Prefix beam decoding for the deployed SVTR CTC head."""

from __future__ import annotations

import json
import math
from pathlib import Path
import re

import numpy as np


def _logadd(first: float, second: float) -> float:
    if first == -math.inf:
        return second
    if second == -math.inf:
        return first
    if second > first:
        first, second = second, first
    return first + math.log1p(math.exp(second - first))


class DecoderLanguageModel:
    def __init__(self, path: str | Path, characters: list[str]):
        artifact = json.loads(Path(path).read_text(encoding="utf-8"))
        if artifact.get("version") != 1:
            raise ValueError("Unsupported decoder language model")
        self.characters = characters
        self.trigrams = artifact["trigrams"]
        self.contexts = artifact["contexts"]
        self.words = artifact["words"]
        self.word_pairs = artifact["word_pairs"]
        self.total_words = sum(self.words.values())
        self.vocab_size = len(self.words)

    def character_score(self, prefix: tuple[int, ...], character: str) -> float:
        text = "^^" + "".join(self.characters[index] for index in prefix[-2:]).casefold()
        context = text[-2:]
        return math.log((self.trigrams.get(context + character.casefold(), 0) + 0.1) /
                        (self.contexts.get(context, 0) + 16.3))

    def word_score(self, prefix: tuple[int, ...], character: str) -> float:
        if character.isalnum() or not prefix or not self.characters[prefix[-1]].isalnum():
            return 0.0
        tokens = re.findall(r"\w+", "".join(self.characters[index]
                                              for index in prefix).casefold())
        if not tokens:
            return 0.0
        word = tokens[-1]
        previous = tokens[-2] if len(tokens) > 1 else "^"
        contextual = (self.word_pairs.get(previous + "\u0001" + word, 0) + 0.1) / (
            self.words.get(previous, 0) + 0.1 * self.vocab_size)
        unigram = (self.words.get(word, 0) + 0.1) / (
            self.total_words + 0.1 * self.vocab_size)
        return math.log(0.7 * contextual + 0.3 * unigram)


def decode_ctc(probs: np.ndarray, lm: DecoderLanguageModel,
               beam_size: int = 10, top_k: int = 5) -> str:
    beams: dict[tuple[int, ...], tuple[float, float]] = {(): (0.0, -math.inf)}
    for row in probs:
        top = np.argpartition(row, -top_k)[-top_k:]
        ids = [int(index) for index in top if index != 0 and row[index] >= 1e-4]
        blank = math.log(max(float(row[0]), 1e-30))
        next_beams: dict[tuple[int, ...], tuple[float, float]] = {}

        def add(prefix: tuple[int, ...], value: float, is_blank: bool) -> None:
            pb, pnb = next_beams.get(prefix, (-math.inf, -math.inf))
            if is_blank:
                pb = _logadd(pb, value)
            else:
                pnb = _logadd(pnb, value)
            next_beams[prefix] = (pb, pnb)

        for prefix, (pb, pnb) in beams.items():
            total = _logadd(pb, pnb)
            add(prefix, total + blank, True)
            for index in ids:
                logp = math.log(max(float(row[index]), 1e-30))
                if prefix and index == prefix[-1]:
                    add(prefix, pnb + logp, False)
                    origin = pb
                else:
                    origin = total
                if origin != -math.inf:
                    character = lm.characters[index]
                    score = 0.3 * lm.character_score(prefix, character) + 0.9
                    word_score = lm.word_score(prefix, character)
                    if word_score:
                        score += 0.5 * word_score + 2.5
                    add(prefix + (index,), origin + logp + score, False)
        beams = dict(sorted(next_beams.items(),
                            key=lambda item: _logadd(*item[1]), reverse=True)[:beam_size])
    best = max(beams, key=lambda prefix: _logadd(*beams[prefix]))
    return "".join(lm.characters[index] for index in best)
