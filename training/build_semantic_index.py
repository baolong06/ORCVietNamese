"""Build a real multilingual embedding index from the locked training TSV only."""
import argparse
import json
from pathlib import Path
import sys
import unicodedata

import httpx
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "viz/backend"))
from semantic_retrieval import MODEL_ID, MODEL_REVISION, SentenceEncoder, digest


def download(url, target):
    if target.exists():
        return
    pending = target.with_suffix(target.suffix + ".pending")
    with httpx.stream("GET", url, follow_redirects=True, timeout=60) as response:
        response.raise_for_status()
        with pending.open("wb") as output:
            for chunk in response.iter_bytes(1024*1024):
                output.write(chunk)
    pending.replace(target)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--train", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.train.name != "train.tsv":
        raise ValueError("Use the locked training manifest, never validation/test references")
    summary = json.loads(args.train.with_name("htr_summary.json").read_text(encoding="utf-8"))
    checksum = digest(args.train)
    if checksum != summary["train.tsv_sha256"]:
        raise ValueError("Training manifest differs from the split provenance")
    source_rows = args.train.read_text(encoding="utf-8-sig").splitlines()
    texts = sorted(set(unicodedata.normalize("NFC", row.split("\t",1)[1]).strip() for row in source_rows))
    texts = [text for text in texts if 8 <= len(text) <= 500]
    if (args.output / "index.json").exists():
        raise ValueError("Index exists; use a new folder to preserve index provenance")
    encoder_dir = args.output / "encoder"
    encoder_dir.mkdir(parents=True, exist_ok=True)
    base = f"https://huggingface.co/{MODEL_ID}/resolve/{MODEL_REVISION}"
    for remote, local in [("onnx/model_quint8_avx2.onnx","model.onnx"),("tokenizer.json","tokenizer.json")]:
        print("Downloading " + remote, flush=True)
        download(base + "/" + remote, encoder_dir / local)
    download(base + "/README.md", encoder_dir / "MODEL_CARD.md")
    download("https://www.apache.org/licenses/LICENSE-2.0.txt", encoder_dir / "LICENSE.txt")
    metadata = {"model_id":MODEL_ID, "revision":MODEL_REVISION,
        "sha256":{name:digest(encoder_dir/name) for name in ("model.onnx","tokenizer.json")}}
    (encoder_dir / "model.json").write_text(json.dumps(metadata,indent=2),encoding="utf-8")
    encoder = SentenceEncoder(encoder_dir)
    vectors = []
    for start in range(0,len(texts),32):
        vectors.append(encoder.encode(texts[start:start+32]))
        if start % 320 == 0:
            print(json.dumps({"embedded":min(start+32,len(texts)),"total":len(texts)}),flush=True)
    np.save(args.output / "vectors.npy", np.concatenate(vectors), allow_pickle=False)
    index = {"version":1,"split":"train","model_id":MODEL_ID,"revision":MODEL_REVISION,
        "train_manifest_sha256":checksum,"train_rows":len(source_rows),
        "dimensions":384,"normalized":True,"texts":texts,"vectors_sha256":digest(args.output/"vectors.npy")}
    (args.output / "index.json").write_text(json.dumps(index,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps({"status":"completed","unique_contexts":len(texts),"dimensions":384,"split":"train"}),flush=True)


if __name__ == "__main__":
    main()
