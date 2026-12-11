"""Local multilingual sentence embeddings for bounded, train-only OCR context."""
from __future__ import annotations

from functools import lru_cache
import hashlib
import json
import os
from pathlib import Path
import re

import numpy as np

MODEL_ID = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
MODEL_REVISION = "e8f8c211226b894fcb81acc59f3b34ba3efd5f42"
REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_ROOT = REPO_ROOT / "models/ocr-semantic-retrieval"


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


class SentenceEncoder:
    def __init__(self, folder):
        import onnxruntime as ort
        from tokenizers import Tokenizer
        folder = Path(folder)
        metadata = json.loads((folder / "model.json").read_text(encoding="utf-8"))
        if metadata["model_id"] != MODEL_ID or metadata["revision"] != MODEL_REVISION:
            raise ValueError("Unsupported sentence embedding model")
        for name, checksum in metadata["sha256"].items():
            if name not in {"model.onnx", "tokenizer.json"} or digest(folder / name) != checksum:
                raise ValueError("Embedding model checksum mismatch")
        self.tokenizer = Tokenizer.from_file(str(folder / "tokenizer.json"))
        self.tokenizer.enable_truncation(max_length=128)
        pad_token = "<pad>" if self.tokenizer.token_to_id("<pad>") is not None else "[PAD]"
        pad_id = self.tokenizer.token_to_id(pad_token)
        if pad_id is None:
            raise ValueError("Embedding tokenizer has no padding token")
        self.tokenizer.enable_padding(pad_id=pad_id, pad_token=pad_token)
        options = ort.SessionOptions()
        options.intra_op_num_threads = 2
        options.inter_op_num_threads = 1
        self.session = ort.InferenceSession(str(folder / "model.onnx"), options, providers=["CPUExecutionProvider"])
        self.inputs = {item.name for item in self.session.get_inputs()}

    def encode(self, texts):
        tokens = self.tokenizer.encode_batch(texts)
        data = {"input_ids": np.asarray([t.ids for t in tokens], dtype=np.int64),
                "attention_mask": np.asarray([t.attention_mask for t in tokens], dtype=np.int64),
                "token_type_ids": np.asarray([t.type_ids for t in tokens], dtype=np.int64)}
        output = self.session.run(None, {key:value for key,value in data.items() if key in self.inputs})[0]
        mask = data["attention_mask"][..., None].astype(np.float32)
        if output.ndim != 3 or output.shape[-1] != 384:
            raise ValueError("Unexpected embedding model output")
        vectors = (output * mask).sum(axis=1) / np.maximum(mask.sum(axis=1), 1)
        norms = np.linalg.norm(vectors, axis=1, keepdims=True)
        if not np.isfinite(vectors).all() or np.any(norms <= 0):
            raise ValueError("Invalid embedding values")
        return (vectors / norms).astype(np.float32)


def words(text):
    return set(re.findall(r"\w+", text.casefold()))


class ContextIndex:
    def __init__(self, folder, encoder=None):
        folder = Path(folder)
        self.metadata = json.loads((folder / "index.json").read_text(encoding="utf-8"))
        if (self.metadata.get("version") != 1 or self.metadata.get("split") != "train"
                or self.metadata.get("model_id") != MODEL_ID or self.metadata.get("revision") != MODEL_REVISION):
            raise ValueError("Invalid train-only embedding index")
        if digest(folder / "vectors.npy") != self.metadata["vectors_sha256"]:
            raise ValueError("Embedding index checksum mismatch")
        self.texts = self.metadata["texts"]
        self.vectors = np.load(folder / "vectors.npy", allow_pickle=False)
        if (self.vectors.shape != (len(self.texts), 384) or not np.isfinite(self.vectors).all()
                or not np.allclose(np.linalg.norm(self.vectors, axis=1), 1, atol=0.002)):
            raise ValueError("Invalid index dimensions or normalized vectors")
        self.encoder = encoder or SentenceEncoder(folder / "encoder")

    def search(self, text, top_k=3, minimum=0.68):
        vector = self.encoder.encode([text])[0]
        scores = self.vectors @ vector
        query_words = words(text)
        matches = []
        for index in np.argsort(scores)[::-1][:30]:
            candidate = self.texts[int(index)]
            overlap = len(query_words & words(candidate))
            # Similar topic alone is weak evidence for spelling; reject unrelated context.
            if float(scores[index]) < minimum or overlap < min(2, len(query_words)):
                continue
            matches.append({"id": f"train-context-{int(index)}", "text": candidate,
                            "cosine_similarity": round(float(scores[index]), 4), "reference_only": True})
            if len(matches) >= top_k:
                break
        return matches


@lru_cache(maxsize=2)
def load_index(path, modified):
    return ContextIndex(path)


def semantic_status():
    enabled=os.getenv("OCR_SEMANTIC_ENABLED", "1").lower() not in {"0", "false", "no"}
    path=Path(os.getenv("OCR_SEMANTIC_INDEX",str(DEFAULT_ROOT)))
    if not path.is_absolute():
        path=REPO_ROOT/path
    try:
        data=json.loads((path/'index.json').read_text(encoding='utf-8'))
        configured=(data.get('split')=='train' and data.get('model_id')==MODEL_ID
            and all((path/name).is_file() for name in ['vectors.npy','encoder/model.onnx','encoder/tokenizer.json','encoder/model.json']))
        return {"enabled":enabled,"configured":configured,"model":MODEL_ID,
                "dimensions":384,"contexts":len(data['texts']),"split":"train"}
    except (OSError,ValueError,KeyError):
        return {"enabled":enabled,"configured":False,"model":MODEL_ID}


def retrieve_context(text):
    if os.getenv("OCR_SEMANTIC_ENABLED", "1").lower() in {"0", "false", "no"}:
        return [], {"status": "disabled"}
    path = Path(os.getenv("OCR_SEMANTIC_INDEX", str(DEFAULT_ROOT)))
    if not path.is_absolute():
        path=REPO_ROOT/path
    try:
        index = load_index(str(path), (path / "index.json").stat().st_mtime_ns)
        contexts = index.search(text)
        return contexts, {"status": "used" if contexts else "no_match", "model": MODEL_ID,
                          "dimensions": 384, "context_count": len(contexts),
                          "source_train_sha256": index.metadata["train_manifest_sha256"]}
    except Exception:
        return [], {"status": "unavailable", "message": "Semantic index unavailable; using text-only OCR candidates."}


def candidate_similarities(original, alternatives, contexts=()):
    """Annotate semantic consistency, never convert similarity into OCR confidence."""
    if not alternatives or os.getenv("OCR_SEMANTIC_ENABLED", "1").lower() in {"0", "false", "no"}:
        return alternatives
    path = Path(os.getenv("OCR_SEMANTIC_INDEX", str(DEFAULT_ROOT)))
    if not path.is_absolute():
        path=REPO_ROOT/path
    try:
        index = load_index(str(path), (path / "index.json").stat().st_mtime_ns)
        vectors = index.encoder.encode(
            [original] + [item["text"] for item in alternatives] + [item["text"] for item in contexts])
        candidate_vectors = vectors[1:1 + len(alternatives)]
        scores = candidate_vectors @ vectors[0]
        annotated = [{**item, "semantic_similarity_to_ocr": round(float(score), 4)}
                     for item, score in zip(alternatives, scores)]
        if contexts:
            context_scores = candidate_vectors @ vectors[1 + len(alternatives):].T
            for item, row in zip(annotated, context_scores):
                closest = int(np.argmax(row))
                item["semantic_similarity_to_context"] = round(float(row[closest]), 4)
                item["closest_context_id"] = contexts[closest]["id"]
        return annotated
    except Exception:
        return alternatives
