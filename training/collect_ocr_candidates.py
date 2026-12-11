"""Collect validation OCR alternatives for a fixed, reference-blind postprocessor check."""
import argparse
import hashlib
import json
from pathlib import Path
import random
import time

from train_htr import Images, greedy, manifest, np, paddle
from context_htr import model_from_provenance
from ctc_candidates import visual_hypotheses


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path, required=True)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--count", type=int, default=32)
    parser.add_argument("--seed", type=int, default=20261201)
    args = parser.parse_args()
    if args.output.exists():
        raise ValueError("Output exists; choose a new file")
    provenance = json.loads((args.run / "provenance.json").read_text(encoding="utf-8"))
    manifest_hash = hashlib.sha256(args.manifest.read_bytes()).hexdigest()
    if args.manifest.name != "val.tsv" or manifest_hash != provenance['manifest_sha256']['val.tsv']:
        raise ValueError("Use the locked validation manifest, not the final test")
    checkpoint = args.run / "best.pdparams"
    actual_hash = hashlib.sha256(checkpoint.read_bytes()).hexdigest()
    deployment = json.loads((args.run / "deployment.json").read_text(encoding="utf-8"))
    if actual_hash != deployment['checkpoint_sha256']:
        raise ValueError("Selected checkpoint mismatch")
    rows = manifest(args.manifest)
    selected = random.Random(args.seed).sample(range(len(rows)), args.count)
    characters = provenance['alphabet']
    # Empty labels keep preprocessing and model input independent of references.
    dataset = Images([(rows[i][0], "") for i in selected], {},
                     provenance['arguments']['line_width'], provenance['arguments']['height'])
    paddle.set_device('gpu:0')
    model = model_from_provenance(provenance)
    model.set_state_dict(paddle.load(str(checkpoint)))
    model.eval()
    output = []
    start = time.monotonic()
    for number, index in enumerate(selected):
        pixels = dataset.get(number)
        image = paddle.to_tensor((1. - pixels.astype(np.float32) / 127.5)[None, None])
        lengths = paddle.to_tensor([pixels.shape[1] // 4], dtype='int64')
        with paddle.no_grad():
            logits = model(image, lengths)
            text = greedy(logits, lengths, characters)[0]
            probabilities = paddle.nn.functional.softmax(logits, axis=-1).numpy()[0]
        candidates = visual_hypotheses(probabilities, characters)
        output.append({'validation_index': index, 'reference': rows[index][1],
                       'ocr': {'text': text, 'visual_candidates': candidates}})
        if (number + 1) % 4 == 0:
            print(json.dumps({'completed': number + 1, 'total': args.count}), flush=True)
    result = {'seed': args.seed, 'count': args.count, 'split': 'val',
              'checkpoint_sha256': actual_hash, 'manifest_sha256': manifest_hash,
              'device': paddle.device.get_device(), 'gpu': paddle.device.cuda.get_device_name(),
              'labels_used_for_input': False, 'llm': False, 'elapsed': round(time.monotonic()-start, 3),
              'rows': output}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')


if __name__ == '__main__':
    main()
