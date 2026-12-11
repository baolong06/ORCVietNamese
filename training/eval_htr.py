"""Explicit evaluation of a selected visual HTR checkpoint, with greedy CTC only."""
import argparse
import hashlib
import json
from pathlib import Path

from train_htr import HTR, Images, evaluate, manifest, paddle
from context_htr import model_from_provenance


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path, required=True)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--batch-size", type=int)
    args = parser.parse_args()
    if args.output.exists():
        raise ValueError("Evaluation output already exists; choose a new file.")
    paddle.set_device("gpu:0")
    provenance = json.loads((args.run / "provenance.json").read_text(encoding="utf-8"))
    characters = provenance["alphabet"]
    checkpoint = args.run / "best.pdparams"
    model = model_from_provenance(provenance)
    model.set_state_dict(paddle.load(str(checkpoint)))
    dataset = Images(manifest(args.manifest), {c:i+1 for i,c in enumerate(characters)},
                     provenance["arguments"]["line_width"], provenance["arguments"]["height"])
    batch_size = args.batch_size or (8 if provenance.get("padding_mode") == "masked" else 1)
    metrics = evaluate(model, dataset, characters, batch_size, args.output)
    result = json.loads(args.output.read_text(encoding="utf-8"))
    result["provenance"] = {"checkpoint_sha256": hashlib.sha256(checkpoint.read_bytes()).hexdigest(),
                            "manifest_sha256": hashlib.sha256(args.manifest.read_bytes()).hexdigest(),
                            "device": paddle.device.get_device(), "llm":False, "language_model":False,
                            "padding_mode":provenance.get("padding_mode", "legacy"), "batch_size":batch_size}
    args.output.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps(metrics),flush=True)


if __name__ == "__main__":
    main()
