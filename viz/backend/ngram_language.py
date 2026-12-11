"""Train-only trigram evidence for OCR candidates; never generate replacement text."""
from __future__ import annotations

from collections import Counter, defaultdict
from functools import lru_cache
import hashlib
import json
import math
import os
from pathlib import Path
import re
import unicodedata

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_MODEL = ROOT / "models/ocr-ngram/language_model.json"
TRAIN_SHA256 = "0de3b726780cf6b6dce41996c543ad3372d853f3f2f4673b09f0c0d2759d2b73"
BOS, EOS, UNK = "<s>", "</s>", "<unk>"
SEPARATOR = "\u0001"


def tokenize(text):
    # Vietnamese space-delimited syllables plus punctuation, not segmented words.
    return re.findall(r"\w+|[^\w\s]", unicodedata.normalize("NFC", text).casefold())


def checksum(data):
    canonical = json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def train_model(texts, source_sha256, minimum_count=2):
    if minimum_count < 1:
        raise ValueError("Minimum token count must be positive")
    sentences = [tokenize(text) for text in texts]
    if not sentences or any(not sentence for sentence in sentences):
        raise ValueError("Training sentences must not be empty")
    raw = Counter(token for sentence in sentences for token in sentence)
    vocabulary = {token for token, count in raw.items() if count >= minimum_count}
    unigrams = Counter()
    bigrams, trigrams = defaultdict(Counter), defaultdict(Counter)
    for sentence in sentences:
        tokens = [token if token in vocabulary else UNK for token in sentence] + [EOS]
        history = [BOS, BOS]
        for token in tokens:
            unigrams[token] += 1
            bigrams[history[-1]][token] += 1
            trigrams[SEPARATOR.join(history[-2:])][token] += 1
            history.append(token)
    # An explicit unknown category ensures finite probabilities on new text.
    unigrams.setdefault(UNK, 0)
    data = {"version": 1, "order": 3, "split": "train", "smoothing": "witten_bell_lidstone",
            "tokenization": "NFC_casefold_syllables_and_punctuation_v1", "unigram_alpha": 0.1,
            "minimum_count": minimum_count, "train_manifest_sha256": source_sha256,
            "train_rows": len(sentences), "unigrams": dict(unigrams),
            "bigrams": {key: dict(value) for key, value in bigrams.items()},
            "trigrams": {key: dict(value) for key, value in trigrams.items()}}
    return {**data, "content_sha256": checksum(data)}


class NgramModel:
    def __init__(self, data, expected_train_sha256=TRAIN_SHA256):
        content = {key: value for key, value in data.items() if key != "content_sha256"}
        if checksum(content) != data.get("content_sha256"):
            raise ValueError("N-gram artifact checksum mismatch")
        if (data.get("version") != 1 or data.get("order") != 3 or data.get("split") != "train"
                or data.get("smoothing") != "witten_bell_lidstone"
                or data.get("tokenization") != "NFC_casefold_syllables_and_punctuation_v1"
                or data.get("train_manifest_sha256") != expected_train_sha256):
            raise ValueError("N-gram model must use the selected OCR train split")
        self.metadata = data
        self.unigrams = data["unigrams"]
        self.vocabulary = set(self.unigrams)
        self.total = sum(self.unigrams.values())
        self.alpha = data["unigram_alpha"]
        if (self.total <= 0 or UNK not in self.vocabulary or EOS not in self.vocabulary
                or any(not isinstance(n, int) or n < 0 for n in self.unigrams.values())
                or not isinstance(self.alpha, (int, float)) or not math.isfinite(self.alpha)
                or self.alpha <= 0):
            raise ValueError("Invalid n-gram vocabulary")
        self.tables = []
        for name in ("bigrams", "trigrams"):
            table = data[name]
            for counts in table.values():
                if not counts or any(not isinstance(n, int) or n <= 0 for n in counts.values()):
                    raise ValueError("Invalid n-gram counts")
            self.tables.append({key: (counts, sum(counts.values()), len(counts))
                                for key, counts in table.items()})

    def probability(self, token, history):
        token = token if token in self.vocabulary else UNK
        history = [token if token == BOS or token in self.vocabulary else UNK for token in history]
        probability = (self.unigrams.get(token, 0) + self.alpha) / (
            self.total + self.alpha * len(self.vocabulary))
        for order, table in enumerate(self.tables, 1):
            if len(history) < order:
                continue
            context = SEPARATOR.join(history[-order:])
            if context in table:
                counts, total, types = table[context]
                probability = (counts.get(token, 0) + types * probability) / (total + types)
        return probability

    def score(self, text):
        tokens = tokenize(text)
        history = [BOS, BOS]
        score = 0.0
        unknown = sum(token not in self.vocabulary for token in tokens)
        for token in tokens + [EOS]:
            score += math.log(self.probability(token, history))
            history.append(token)
        return {"ngram_log_probability": round(score, 6),
                "ngram_mean_log_probability": round(score / (len(tokens) + 1), 6),
                "ngram_token_count": len(tokens) + 1,
                "ngram_oov_ratio": round(unknown / max(len(tokens), 1), 6)}


@lru_cache(maxsize=2)
def load_model(path, modified):
    return NgramModel(json.loads(Path(path).read_text(encoding="utf-8")))


def model_path():
    path = Path(os.getenv("OCR_NGRAM_MODEL", str(DEFAULT_MODEL)))
    return path if path.is_absolute() else ROOT / path


def ngram_enabled():
    # Opt in after a validation comparison; no implicit change to the selector.
    return os.getenv("OCR_NGRAM_ENABLED", "0").lower() in {"1", "true", "yes"}


def annotate_candidates(candidates):
    if not ngram_enabled():
        return candidates, {"status": "disabled"}
    try:
        path = model_path()
        model = load_model(str(path), path.stat().st_mtime_ns)
        return [{**item, **model.score(item["text"])} for item in candidates], {
            "status": "used", "order": 3, "split": "train", "train_rows": model.metadata["train_rows"],
            "train_manifest_sha256": model.metadata["train_manifest_sha256"],
            "content_sha256": model.metadata["content_sha256"]}
    except (OSError, ValueError, KeyError, TypeError):
        return candidates, {"status": "unavailable", "message": "N-gram scores unavailable; keeping OCR candidates."}


def ngram_status():
    if not ngram_enabled():
        return {"enabled": False, "configured": False}
    try:
        path = model_path()
        model = load_model(str(path), path.stat().st_mtime_ns)
        return {"enabled": True, "configured": True, "order": 3, "split": "train",
                "train_rows": model.metadata["train_rows"], "vocabulary": len(model.vocabulary)}
    except (OSError, ValueError, KeyError, TypeError):
        return {"enabled": True, "configured": False}
