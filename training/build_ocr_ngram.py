"""Fit a text-only trigram model using the locked OCR training manifest."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "viz/backend"))
from ngram_language import TRAIN_SHA256, NgramModel, train_model


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--train", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        raise ValueError("Output exists; choose a new file to preserve provenance")
    source = args.train.read_bytes()
    source_hash = hashlib.sha256(source).hexdigest()
    summary = json.loads(args.train.with_name("htr_summary.json").read_text(encoding="utf-8"))
    if (args.train.name != "train.tsv" or source_hash != TRAIN_SHA256
            or source_hash != summary["train.tsv_sha256"]):
        raise ValueError("Only the locked OCR train.tsv may train this language model")
    texts = [row.split("\t", 1)[1] for row in source.decode("utf-8-sig").splitlines()]
    artifact = train_model(texts, source_hash)
    model = NgramModel(artifact)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(artifact, ensure_ascii=False, sort_keys=True,
                                     separators=(",", ":")) + "\n", encoding="utf-8")
    print(json.dumps({"split": "train", "rows": len(texts), "vocabulary": len(model.vocabulary),
                      "source_sha256": source_hash, "content_sha256": artifact["content_sha256"]}))


if __name__ == "__main__":
    main()
