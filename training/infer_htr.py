"""Recognize an unlabeled line image with the trained visual model; no LLM."""
import argparse
import base64
import hashlib
import io
import json
from pathlib import Path
import sys
import time

from train_htr import HTR, Images, greedy, np, paddle
from context_htr import model_from_provenance
from PIL import Image


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path, required=True)
    parser.add_argument("--image", type=Path, required=True)
    parser.add_argument("--json-marker", action="store_true", help="Emit machine-readable result for the web adapter")
    parser.add_argument("--include-preview", action="store_true", help="Include the exact grayscale input as a PNG data URL")
    parser.add_argument("--expected-checkpoint-sha256")
    args = parser.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    provenance = json.loads((args.run / "provenance.json").read_text(encoding="utf-8"))
    checkpoint = args.run / "best.pdparams"
    checkpoint_sha256 = hashlib.sha256(checkpoint.read_bytes()).hexdigest()
    if args.expected_checkpoint_sha256 and checkpoint_sha256 != args.expected_checkpoint_sha256:
        raise ValueError("Checkpoint SHA-256 differs from the selected deployment")
    characters = provenance["alphabet"]
    paddle.set_device("gpu:0")
    model = model_from_provenance(provenance)
    model.set_state_dict(paddle.load(str(checkpoint)))
    model.eval()
    # No transcript is available or used to determine this image's geometry.
    dataset = Images([(str(args.image.resolve()), "")], {},
        provenance["arguments"]["line_width"], provenance["arguments"]["height"])
    pixels = dataset.get(0)
    data = paddle.to_tensor((1. - pixels.astype(np.float32) / 127.5)[None, None])
    lengths = paddle.to_tensor([pixels.shape[1] // 4], dtype="int64")
    start = time.perf_counter()
    with paddle.no_grad():
        text = greedy(model(data, lengths), lengths, characters)[0]
    result = {"text": text, "conf": None, "seconds": time.perf_counter()-start,
              "decoder": "greedy CTC", "llm": False, "checkpoint_sha256": checkpoint_sha256}
    if args.include_preview:
        buffer = io.BytesIO()
        Image.fromarray(pixels).save(buffer, format="PNG")
        result["input_preview"] = "data:image/png;base64," + base64.b64encode(buffer.getvalue()).decode("ascii")
    print(("OCR_RESULT_JSON=" if args.json_marker else "") + json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
