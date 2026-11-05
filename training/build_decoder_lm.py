"""Build the SVTR decoder language model from a train-only TSV manifest."""

from __future__ import annotations

import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--train", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()

    source = args.train.read_bytes()
    lines = [line.split("\t", 1)[1] for line in source.decode("utf-8-sig").splitlines()]
    if any(not line for line in lines):
        raise ValueError("Empty training label")

    trigrams: Counter[str] = Counter()
    contexts: Counter[str] = Counter()
    words: Counter[str] = Counter()
    word_pairs: Counter[str] = Counter()
    for line in lines:
        tokens = re.findall(r"\w+", line.casefold())
        words.update(tokens)
        word_pairs.update(previous + "\u0001" + current
                          for previous, current in zip(["^"] + tokens, tokens))
        padded = "^^" + line.casefold() + "$"
        for index in range(2, len(padded)):
            context = padded[index - 2:index]
            contexts[context] += 1
            trigrams[context + padded[index]] += 1

    artifact = {
        "version": 1,
        "source_sha256": hashlib.sha256(source).hexdigest(),
        "train_rows": len(lines),
        "trigrams": dict(trigrams),
        "contexts": dict(contexts),
        "words": dict(words),
        "word_pairs": dict(word_pairs),
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(artifact, ensure_ascii=False, separators=(",", ":")),
                           encoding="utf-8")
    print(json.dumps({"rows": len(lines), "words": len(words),
                      "trigrams": len(trigrams), "output": str(args.output)}))


if __name__ == "__main__":
    main()
