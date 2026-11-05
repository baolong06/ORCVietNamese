"""Validation error strata and paired document bootstrap; no model or test access."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import random
import unicodedata

from rapidfuzz.distance import DamerauLevenshtein, Levenshtein


def summarize(rows):
    counts = Counter()
    substitutions = Counter()
    strata = defaultdict(lambda: [0, 0, 0, 0])
    for row in rows:
        target, pred = row["target"], row["prediction"]
        ec = Levenshtein.distance(target, pred)
        ew = Levenshtein.distance(target.split(), pred.split())
        digit = any(c.isdigit() for c in target)
        group = strata["with_digits" if digit else "without_digits"]
        group[0] += 1
        group[1] += ec
        group[2] += len(target)
        group[3] += target == pred
        for op in Levenshtein.editops(target, pred):
            char = target[op.src_pos] if op.tag != "insert" else pred[op.dest_pos]
            counts[(op.tag, "space" if char == " " else "digit" if char.isdigit() else "other")] += 1
            if op.tag == "replace":
                substitutions[(target[op.src_pos], pred[op.dest_pos])] += 1
    chars = sum(len(row["target"]) for row in rows)
    words = sum(len(row["target"].split()) for row in rows)
    return {
        "samples": len(rows),
        "levenshtein_cer": sum(Levenshtein.distance(r["target"], r["prediction"]) for r in rows) / chars,
        "levenshtein_wer": sum(Levenshtein.distance(r["target"].split(), r["prediction"].split()) for r in rows) / words,
        "damerau_levenshtein_cer": sum(DamerauLevenshtein.distance(r["target"], r["prediction"]) for r in rows) / chars,
        "damerau_levenshtein_wer": sum(DamerauLevenshtein.distance(r["target"].split(), r["prediction"].split()) for r in rows) / words,
        "exact_lines": sum(row["target"] == row["prediction"] for row in rows),
        "error_operations": [{"operation":k[0], "character_kind":k[1], "count":v} for k,v in counts.most_common()],
        "common_substitutions": [{"target":k[0], "prediction":k[1], "count":v} for k,v in substitutions.most_common(20)],
        "strata": {k:{"samples":v[0], "cer":v[1]/v[2], "exact_lines":v[3]} for k,v in strata.items()},
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline", type=Path, required=True)
    parser.add_argument("--candidate", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    baseline = json.loads(args.baseline.read_text(encoding="utf-8"))["predictions"]
    result = {"baseline":summarize(baseline)}
    if args.candidate:
        candidate = json.loads(args.candidate.read_text(encoding="utf-8"))["predictions"]
        by_image = {r["image"]:r for r in candidate}
        if set(by_image) != {r["image"] for r in baseline}:
            raise ValueError("Comparison must contain exactly the same image set")
        groups = defaultdict(lambda:[0,0,0])
        improved = worsened = unchanged = 0
        for r in baseline:
            c = by_image[r["image"]]
            if c["target"] != r["target"]:
                raise ValueError("Reference labels differ")
            before = Levenshtein.distance(r["target"], r["prediction"])
            after = Levenshtein.distance(c["target"], c["prediction"])
            improved += after < before
            worsened += after > before
            unchanged += after == before
            g = groups[Path(r["image"]).parent.name]
            g[0] += before
            g[1] += after
            g[2] += len(r["target"])
        values = list(groups.values())
        rng = random.Random(20261105)
        deltas = []
        for _ in range(2000):
            sample = rng.choices(values, k=len(values))
            deltas.append(sum(v[0]-v[1] for v in sample) / sum(v[2] for v in sample))
        deltas.sort()
        result.update(candidate=summarize(candidate), paired_lines={"improved":improved,"worsened":worsened,"unchanged":unchanged},
            document_bootstrap={"seed":20261105,"replicates":2000,"groups":len(values),
                "cer_reduction_95_percentile_interval":[deltas[50],deltas[1949]],
                "limitation":"conditional on a validation-selected candidate; not an independent significance claim"})
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k:v for k,v in result.items() if k not in {"baseline","candidate"}}))


if __name__ == "__main__":
    main()
