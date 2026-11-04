"""Create source-group-safe UIT-HWDB line manifests from the current local files.

The original test partition is kept. The generated development partition is
for model selection, but it is not unseen relative to the historical checkpoint.
"""

from __future__ import annotations

import argparse
from collections import defaultdict
import csv
import hashlib
from itertools import combinations
import json
import math
from pathlib import Path
import random
import unicodedata

from PIL import Image
from rapidfuzz.fuzz import ratio


def digest(path: Path) -> str:
    hasher = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            hasher.update(block)
    return hasher.hexdigest()


def image_order(item: tuple[str, str]) -> tuple[int, str]:
    name = item[0]
    stem = Path(name).stem
    return (int(stem) if stem.isdigit() else 10**9, name)


def text_key(text: str) -> str:
    return "".join(char.casefold() for char in text if char.isalnum())


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--line-root", type=Path, required=True,
                        help="Directory containing train_data/ and test_data/ with label.json files")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--seed", type=int, default=2026)
    args = parser.parse_args()
    root = args.line_root.resolve(strict=True)
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=True)

    rows: list[dict[str, object]] = []
    documents: dict[str, str] = {}
    for source_split in ("train_data", "test_data"):
        split_dir = root / source_split
        if not split_dir.is_dir():
            raise FileNotFoundError(split_dir)
        for folder in sorted(split_dir.iterdir()):
            if not folder.is_dir():
                continue
            label_path = folder / "label.json"
            labels = json.loads(label_path.read_text(encoding="utf-8-sig"))
            if not isinstance(labels, dict):
                raise ValueError(f"Expected object in {label_path}")
            source = folder.relative_to(root).as_posix()
            ordered = sorted(labels.items(), key=image_order)
            source_text: list[str] = []
            for name, raw in ordered:
                if not isinstance(raw, str):
                    raise ValueError(f"Non-string label: {source}/{name}")
                text = unicodedata.normalize("NFC", raw).strip()
                if not text or "\t" in text or "\n" in text or "\r" in text:
                    raise ValueError(f"Invalid label: {source}/{name}")
                image = (folder / name).resolve(strict=True)
                if not image.is_relative_to(folder.resolve()):
                    raise ValueError(f"Image outside document folder: {source}/{name}")
                with Image.open(image) as bitmap:
                    bitmap.load()
                    width, height = bitmap.size
                rows.append({"path": str(image), "relative_path": image.relative_to(root).as_posix(),
                             "text": text, "source_document": source,
                             "original_split": "test" if source_split == "test_data" else "train",
                             "width": width, "height": height, "sha256": digest(image)})
                source_text.append(text)
            documents[source] = text_key(" ".join(source_text))

    actual = {path.relative_to(root).as_posix() for path in root.rglob("*.jpg")}
    listed = {str(row["relative_path"]) for row in rows}
    if actual != listed or len(listed) != len(rows):
        raise ValueError(f"Image/label mismatch: images={len(actual)}, labels={len(rows)}")

    parent = {source: source for source in documents}

    def find(source: str) -> str:
        while parent[source] != source:
            parent[source] = parent[parent[source]]
            source = parent[source]
        return source

    def union(first: str, second: str) -> None:
        first, second = find(first), find(second)
        if first != second:
            parent[max(first, second)] = min(first, second)

    similar_pairs = 0
    for first, second in combinations(sorted(documents), 2):
        x, y = documents[first], documents[second]
        if not x or not y:
            continue
        if x == y:
            score = 100.0
        elif min(len(x), len(y)) >= 80 and min(len(x), len(y)) / max(len(x), len(y)) >= .8:
            score = ratio(x, y, score_cutoff=90)
        else:
            continue
        if score >= 90:
            union(first, second)
            similar_pairs += 1

    by_hash: dict[str, set[str]] = defaultdict(set)
    for row in rows:
        by_hash[str(row["sha256"])].add(str(row["source_document"]))
    for sources in by_hash.values():
        ordered = sorted(sources)
        for source in ordered[1:]:
            union(ordered[0], source)
    for row in rows:
        row["group"] = find(str(row["source_document"]))

    test_groups = {str(row["group"]) for row in rows if row["original_split"] == "test"}
    remaining = sorted({str(row["group"]) for row in rows
                        if row["original_split"] == "train" and row["group"] not in test_groups})
    random.Random(args.seed).shuffle(remaining)
    val_groups = set(remaining[:max(1, round(len(remaining) * .1))])
    for row in rows:
        if row["original_split"] == "test":
            row["split"], row["exclusion_reason"] = "test", ""
        elif row["group"] in test_groups:
            row["split"], row["exclusion_reason"] = "exclude", "document_overlap_with_test"
        elif row["group"] in val_groups:
            row["split"], row["exclusion_reason"] = "val", ""
        else:
            row["split"], row["exclusion_reason"] = "train", ""

    clean = [row for row in rows if row["split"] != "exclude"]
    for key in ("group", "sha256"):
        across: dict[str, set[str]] = defaultdict(set)
        for row in clean:
            across[str(row[key])].add(str(row["split"]))
        if any(len(splits) > 1 for splits in across.values()):
            raise AssertionError(f"Cross-split {key} leakage")

    columns = list(rows[0])
    for name, selected in (("line_all.csv", rows), ("line_clean.csv", clean)):
        with (output / name).open("w", encoding="utf-8-sig", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=columns)
            writer.writeheader()
            writer.writerows(selected)
    for split in ("train", "val", "test"):
        with (output / f"{split}.tsv").open("w", encoding="utf-8", newline="") as stream:
            for row in clean:
                if row["split"] == split:
                    stream.write(f"{row['path']}\t{row['text']}\n")

    summary = {
        "total_rows": len(rows), "documents": len(documents),
        "similar_document_pairs": similar_pairs,
        "split_counts": {split: sum(row["split"] == split for row in rows)
                         for split in ("train", "val", "test", "exclude")},
        "group_counts": {split: len({row["group"] for row in rows if row["split"] == split})
                         for split in ("train", "val", "test", "exclude")},
        "manifest_sha256": {split: digest(output / f"{split}.tsv")
                            for split in ("train", "val", "test")},
        "source_root": str(root), "seed": args.seed,
    }
    (output / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2),
                                          encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
