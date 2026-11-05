"""Add word crops to the line split without crossing source-document boundaries."""
from __future__ import annotations

import argparse
from collections import Counter
import csv
import hashlib
import json
from pathlib import Path
import unicodedata
import string


def vietnamese_inventory():
    characters = set(string.ascii_letters + string.digits + " đĐ")
    for vowel in "aăâeêioôơuưy":
        for tone in ("", "\u0300", "\u0301", "\u0309", "\u0303", "\u0323"):
            composed = unicodedata.normalize("NFC", vowel + tone)
            characters.update(composed + composed.upper())
    return characters


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, required=True)
    parser.add_argument("--word-root", type=Path, required=True)
    args = parser.parse_args()
    with (args.data / "line_all.csv").open(encoding="utf-8-sig", newline="") as stream:
        lines = list(csv.DictReader(stream))
    documents = {r["source_document"]: r["split"] for r in lines}
    words = {split: [] for split in ("train", "val", "test")}
    excluded = Counter()
    seen = set()
    # Hash held-out crops first so identical training crops can be excluded.
    heldout_hashes = set()
    training_candidates = []
    for source, split in sorted(documents.items(), key=lambda p: p[1] == "train"):
        if split not in words:
            continue
        folder = args.word_root / source
        labels = json.loads((folder / "label.json").read_text(encoding="utf-8-sig"))
        for name, label in sorted(labels.items()):
            text = unicodedata.normalize("NFC", label).strip()
            path = (folder / name).resolve()
            if not text or "\n" in text or "\t" in text or not path.is_file():
                excluded["invalid_word"] += 1
                continue
            sha = hashlib.sha256(path.read_bytes()).hexdigest()
            if split != "train":
                heldout_hashes.add(sha)
                words[split].append((str(path), text))
            else:
                training_candidates.append((str(path), text, sha))
    for path, text, sha in training_candidates:
        if sha in heldout_hashes:
            excluded["word_hash_in_heldout"] += 1
        elif sha in seen:
            excluded["duplicate_training_word"] += 1
        else:
            words["train"].append((path, text))
            seen.add(sha)
    for split, rows in words.items():
        (args.data / f"word_{split}.tsv").write_text(
            "".join(f"{path}\t{text}\n" for path, text in rows), encoding="utf-8")
    train_labels = [r["text"] for r in lines if r["split"] == "train"]
    train_labels += [text for _, text in words["train"]]
    observed = set("".join(train_labels))
    alphabet = sorted(observed | vietnamese_inventory())
    (args.data / "alphabet.json").write_text(json.dumps(alphabet, ensure_ascii=False), encoding="utf-8")
    known = set(alphabet)
    oov = {}
    for split in ("val", "test"):
        labels = [r["text"] for r in lines if r["split"] == split]
        oov[split] = sorted(set("".join(labels)) - known)
    summary = {
        "word_counts": {s: len(r) for s, r in words.items()}, "excluded": dict(excluded),
        "alphabet_from": "fixed Vietnamese/ASCII inventory + observed train punctuation; no heldout vocabulary",
        "alphabet_size": len(alphabet), "unobserved_inventory_characters": sorted(set(alphabet) - observed),
        "ctc_classes_including_blank": len(alphabet) + 1, "line_oov": oov,
        "paragraphs": "excluded: multiline crops require a separate layout/segmentation model",
        "source_boundaries": "inherited from line_all.csv; training words sharing heldout image hashes removed",
    }
    for name in ("train.tsv", "val.tsv", "test.tsv", "word_train.tsv", "alphabet.json"):
        summary[name + "_sha256"] = hashlib.sha256((args.data / name).read_bytes()).hexdigest()
    (args.data / "htr_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=True), flush=True)


if __name__ == "__main__":
    main()
