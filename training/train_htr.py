"""Compact CNN-BiLSTM-CTC trained on images/transcripts, with greedy-only evaluation.

No web backend, language model, API key or external text decoder is imported.
"""
from __future__ import annotations

import argparse
from collections import OrderedDict
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import math
import os
from pathlib import Path
import random
import subprocess
import sys
import time
import unicodedata

_dll_handles = []
for folder in (Path(sys.prefix) / "Lib/site-packages/nvidia").glob("*/bin"):
    os.environ["PATH"] = str(folder) + os.pathsep + os.environ["PATH"]
    if hasattr(os, "add_dll_directory"):
        _dll_handles.append(os.add_dll_directory(str(folder)))

import cv2
import numpy as np
import paddle
from paddle import nn
from rapidfuzz.distance import Levenshtein

cv2.setNumThreads(1)


class HTR(nn.Layer):
    def __init__(self, classes, padding_mode="legacy"):
        super().__init__()
        if padding_mode not in {"legacy", "masked"}:
            raise ValueError("Unknown padding mode")
        self.padding_mode = padding_mode
        layers = []
        channels = [1, 32, 64, 128, 192, 256]
        pools = [(2, 2), (2, 2), (2, 1), (2, 1), (3, 1)]
        for cin, cout, pool in zip(channels, channels[1:], pools):
            layers += [nn.Conv2D(cin, cout, 3, padding=1, bias_attr=False),
                       nn.GroupNorm(8, cout), nn.LeakyReLU(0.1),
                       nn.MaxPool2D(pool, stride=pool)]
        self.cnn = nn.Sequential(*layers)
        self.rnn = nn.LSTM(256, 128, num_layers=2, direction="bidirectional", dropout=0.2)
        self.dropout = nn.Dropout(0.2)
        self.head = nn.Linear(256, classes)

    def extract_features(self, image, lengths):
        if self.padding_mode == "legacy":
            features = self.cnn(image)
        else:
            widths = lengths * 4
            features = image
            for layer in self.cnn:
                mask = (paddle.arange(features.shape[-1])[None, None, None, :]
                        < widths[:, None, None, None]).astype(features.dtype)
                features = features * mask
                if isinstance(layer, nn.GroupNorm):
                    features = masked_group_norm(features, widths, layer)
                else:
                    features = layer(features)
                    if isinstance(layer, nn.MaxPool2D):
                        stride = layer.stride
                        widths = widths // (stride if isinstance(stride, int) else stride[-1])
            mask = (paddle.arange(features.shape[-1])[None, None, None, :]
                    < widths[:, None, None, None]).astype(features.dtype)
            features = features * mask
        return features.squeeze(2).transpose([0, 2, 1])

    def forward(self, image, lengths):
        features = self.extract_features(image, lengths)
        sequence, _ = self.rnn(features, sequence_length=lengths)
        return self.head(self.dropout(sequence))


def masked_group_norm(features, widths, layer):
    """Exclude right padding from spatial normalization; keep checkpoint affine weights."""
    batch, channels, height, width = features.shape
    groups = 8
    values = features.astype("float32").reshape([batch, groups, channels // groups, height, width])
    mask = (paddle.arange(width)[None, None, None, None, :]
            < widths[:, None, None, None, None]).astype("float32")
    count = widths.astype("float32").reshape([batch, 1, 1, 1, 1]) * (channels // groups * height)
    mean = (values * mask).sum(axis=[2, 3, 4], keepdim=True) / count
    variance = ((values-mean).square() * mask).sum(axis=[2, 3, 4], keepdim=True) / count
    normalized = ((values-mean) * paddle.rsqrt(variance + 1e-5)).reshape(features.shape)
    result = normalized * layer.weight.reshape([1, channels, 1, 1]) + layer.bias.reshape([1, channels, 1, 1])
    return result.astype(features.dtype)


def manifest(path):
    rows = []
    for line in Path(path).read_text(encoding="utf-8-sig").splitlines():
        image, text = line.split("\t", 1)
        rows.append((image, unicodedata.normalize("NFC", text)))
    if not rows:
        raise ValueError(f"Empty manifest: {path}")
    return rows


def safe_gray(path):
    data = np.fromfile(path, dtype=np.uint8)
    gray = cv2.imdecode(data, cv2.IMREAD_GRAYSCALE)
    if gray is None:
        raise ValueError(f"Unreadable image: {path}")
    _, ink = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
    row = (ink > 0).sum(1)
    mask = (row >= max(3, gray.shape[1] * .002)).astype(np.uint8)
    if mask.any():
        mask = cv2.morphologyEx(mask[:, None], cv2.MORPH_CLOSE,
            np.ones((max(3, round(gray.shape[0] * .025)), 1), np.uint8))[:, 0]
        edges = np.diff(np.r_[0, mask, 0].astype(np.int32))
        bands = list(zip(np.flatnonzero(edges == 1), np.flatnonzero(edges == -1)))
        top, bottom = max(bands, key=lambda p: row[p[0]:p[1]].sum())
        margin = max(4, round((bottom-top) * .12))
        top, bottom = max(0, top-margin), min(gray.shape[0], bottom+margin)
        if bottom-top < gray.shape[0] * .6 and row[top:bottom].sum() >= row.sum() * .98:
            gray = gray[top:bottom]
    return gray


class Images:
    def __init__(self, rows, encoding, width, height=80):
        self.rows, self.encoding, self.width, self.height = rows, encoding, width, height
        self.cache = OrderedDict()
        self.loader = ThreadPoolExecutor(max_workers=8)

    def get(self, index):
        if index not in self.cache:
            path, text = self.rows[index]
            gray = safe_gray(path)
            required = len(text) + sum(a == b for a, b in zip(text, text[1:]))
            width = max(16, min(self.width, math.ceil(self.height * gray.shape[1] / gray.shape[0])))
            width = math.ceil(width / 4) * 4
            if width // 4 < required:
                raise ValueError(f"CTC target infeasible at image-derived width: {path}")
            self.cache[index] = cv2.resize(gray, (width, self.height))
            if len(self.cache) > 120000:
                self.cache.popitem(last=False)
        return self.cache[index]

    def batch(self, indices, augment):
        images = list(self.loader.map(self.get, indices))
        return self.collate(images, indices, augment)

    def collate(self, images, indices, augment):
        widths = [image.shape[1] for image in images]
        data = np.full((len(indices), 1, self.height, max(widths)), -1., dtype=np.float32)
        labels, label_lengths = [], []
        for j, (i, image) in enumerate(zip(indices, images)):
            image = image.astype(np.float32)
            if augment:
                image = np.clip(image * random.uniform(.9, 1.1) + random.uniform(-5, 5), 0, 255)
            data[j, 0, :, :widths[j]] = 1. - image / 127.5
            target = [self.encoding[c] for c in self.rows[i][1]]
            labels.append(target)
            label_lengths.append(len(target))
        padded = np.zeros((len(labels), max(label_lengths)), dtype=np.int32)
        for j, target in enumerate(labels):
            padded[j, :len(target)] = target
        return (paddle.to_tensor(data), paddle.to_tensor(padded),
                paddle.to_tensor(np.array(widths) // 4, dtype="int64"),
                paddle.to_tensor(label_lengths, dtype="int64"))


def greedy(logits, lengths, characters):
    ids = logits.argmax(-1).numpy()
    return ["".join(characters[int(c)-1] for k, c in enumerate(row[:length])
                    if c and (k == 0 or c != row[k-1]))
            for row, length in zip(ids, lengths.numpy())]


def batches(dataset, size, shuffle):
    indices = list(range(len(dataset.rows)))
    if shuffle:
        random.shuffle(indices)
    # Similar widths in each batch reduce padding while keeping random batches.
    chunks = []
    for start in range(0, len(indices), size * 32):
        bucket = sorted(indices[start:start+size*32], key=lambda i: dataset.get(i).shape[1])
        chunks.extend(bucket[i:i+size] for i in range(0, len(bucket), size))
    if shuffle:
        random.shuffle(chunks)
    return chunks


def evaluate(model, dataset, characters, batch_size, output):
    model.eval()
    predictions = []
    with paddle.no_grad():
        for indices in batches(dataset, batch_size, False):
            image, _, lengths, _ = dataset.batch(indices, False)
            texts = greedy(model(image, lengths), lengths, characters)
            for i, pred in zip(indices, texts):
                path, target = dataset.rows[i]
                predictions.append({"image": path, "target": target, "prediction": pred})
    ec = sum(Levenshtein.distance(r["target"], r["prediction"]) for r in predictions)
    ew = sum(Levenshtein.distance(r["target"].split(), r["prediction"].split()) for r in predictions)
    nc = sum(len(r["target"]) for r in predictions)
    nw = sum(len(r["target"].split()) for r in predictions)
    metrics = {"samples": len(predictions), "cer": ec / nc, "wer": ew / nw,
               "exact_match": sum(r["target"] == r["prediction"] for r in predictions) / len(predictions),
               "character_errors": ec, "word_errors": ew,
               "decoder": "greedy CTC; no language model"}
    output.write_text(json.dumps({"metrics": metrics, "predictions": predictions}, ensure_ascii=False, indent=2), encoding="utf-8")
    return metrics


def temperature():
    proc = subprocess.run(["nvidia-smi", "--query-gpu=temperature.gpu", "--format=csv,noheader,nounits"],
                          capture_output=True, text=True, check=True)
    return int(proc.stdout.splitlines()[0])


def cool(limit):
    value = temperature()
    if value >= limit:
        while value >= limit-3:
            print(json.dumps({"event": "cooling", "temperature": value, "resume_below": limit-3}), flush=True)
            time.sleep(5)
            value = temperature()
    return value


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--word-epochs", type=int, default=3)
    parser.add_argument("--line-epochs", type=int, default=40)
    parser.add_argument("--word-batch", type=int, default=48)
    parser.add_argument("--line-batch", type=int, default=8)
    parser.add_argument("--height", type=int, default=80)
    parser.add_argument("--word-width", type=int, default=384)
    parser.add_argument("--line-width", type=int, default=1536)
    parser.add_argument("--lr", type=float, default=0.0003)
    parser.add_argument("--patience", type=int, default=8)
    parser.add_argument("--max-temperature", type=int, default=86)
    parser.add_argument("--seed", type=int, default=20261104)
    parser.add_argument("--padding-mode", choices=["legacy", "masked"], default="masked")
    parser.add_argument("--smoke", action="store_true")
    parser.add_argument("--resume", action="store_true", help="Resume after the latest completed epoch")
    args = parser.parse_args()
    random.seed(args.seed)
    np.random.seed(args.seed)
    paddle.seed(args.seed)
    if not paddle.is_compiled_with_cuda():
        raise RuntimeError("A CUDA Paddle build is required; CPU training is not allowed.")
    paddle.set_device("gpu:0")
    args.output.mkdir(parents=True, exist_ok=True)
    if (args.output / "history.json").exists() and not args.resume:
        raise ValueError("Output already contains a run; use a new directory or --resume.")
    characters = json.loads((args.data / "alphabet.json").read_text(encoding="utf-8"))
    encoding = {c: i+1 for i, c in enumerate(characters)}
    train_rows, val_rows = manifest(args.data / "train.tsv"), manifest(args.data / "val.tsv")
    word_rows = manifest(args.data / "word_train.tsv")
    word_val = manifest(args.data / "word_val.tsv")
    for path, text in train_rows + val_rows + word_rows + word_val:
        if set(text) - set(encoding):
            raise ValueError(f"OOV target: {path}")
    model = HTR(len(characters)+1, args.padding_mode)
    provenance = {"arguments": vars(args) | {"data": str(args.data), "output": str(args.output)},
                  "paddle": paddle.__version__, "device": paddle.device.get_device(),
                  "gpu": paddle.device.cuda.get_device_name(), "initialization": "random; no UIT pretrained checkpoint",
                  "parameters": sum(int(np.prod(p.shape)) for p in model.parameters()),
                  "architecture": "five convolution blocks + two BiLSTM layers + character CTC",
                  "padding_mode": args.padding_mode,
                  "loss": "CTC / target length, averaged per batch", "decoder": "greedy",
                  "llm": False, "language_model": False, "alphabet": characters,
                  "data_summary": json.loads((args.data / "htr_summary.json").read_text(encoding="utf-8")),
                  "source_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    provenance_path = args.output / "provenance.json"
    if args.resume:
        previous = json.loads(provenance_path.read_text(encoding="utf-8"))
        if previous["alphabet"] != characters or previous["data_summary"] != provenance["data_summary"]:
            raise ValueError("Resume data/alphabet differ from the original run.")
        if previous.get("padding_mode", "legacy") != args.padding_mode:
            raise ValueError("Resume normalization differs; use refine_htr.py for a separate repair experiment.")
        (args.output / "resume_provenance.json").write_text(json.dumps(provenance, ensure_ascii=False, indent=2), encoding="utf-8")
    else:
        provenance_path.write_text(json.dumps(provenance, ensure_ascii=False, indent=2), encoding="utf-8")
    print("PROVENANCE " + json.dumps({k:v for k,v in provenance.items() if k not in {"alphabet","data_summary"}}), flush=True)
    optimizer = paddle.optimizer.AdamW(learning_rate=args.lr, parameters=model.parameters(),
                  weight_decay=0.0001, grad_clip=nn.ClipGradByGlobalNorm(5.))
    loss_fn = nn.CTCLoss(blank=0, reduction="none")
    scaler = paddle.amp.GradScaler(init_loss_scaling=128.)
    line_val = Images(val_rows, encoding, args.line_width, args.height)
    history = []
    best, stale = float("inf"), 0
    if args.resume:
        history = json.loads((args.output / "history.json").read_text(encoding="utf-8"))
        model.set_state_dict(paddle.load(str(args.output / "latest.pdparams")))
        optimizer.set_state_dict(paddle.load(str(args.output / "latest.pdopt")))
        best = min(item["validation"]["cer"] for item in history)
        random.seed(args.seed + len(history))
        np.random.seed(args.seed + len(history))
        paddle.seed(args.seed + len(history))
        print("RESUME " + json.dumps({"completed_epochs": len(history), "best_cer": best}), flush=True)
    stages = [("word", word_rows, args.word_width, args.word_batch, args.word_epochs),
              ("line", train_rows, args.line_width, args.line_batch, args.line_epochs)]
    if args.smoke:
        stages = [("smoke", word_rows[:64], args.word_width, 8, 2)]
    for stage, rows, width, batch_size, epochs in stages:
        dataset = Images(rows, encoding, width, args.height)
        for epoch in range(1, epochs+1):
            if any(item["stage"] == stage and item["epoch"] == epoch for item in history):
                continue
            model.train()
            learning_rate = args.lr * (0.05 + 0.95 * (1 + math.cos(math.pi*(epoch-1)/max(1,epochs))) / 2)
            optimizer.set_lr(learning_rate)
            total_loss, seen = 0., 0
            started = time.perf_counter()
            schedule = batches(dataset, batch_size, True)
            for step, indices in enumerate(schedule, 1):
                image, labels, lengths, label_lengths = dataset.batch(indices, True)
                with paddle.amp.auto_cast(level="O1"):
                    logits = model(image, lengths)
                losses = loss_fn(logits.astype("float32").transpose([1, 0, 2]), labels,
                    lengths.cpu(), label_lengths)
                loss = (losses / label_lengths.astype("float32")).mean()
                if not bool(paddle.isfinite(loss).item()):
                    raise FloatingPointError(f"Nonfinite CTC: {stage}/{epoch}/{step}")
                scaler.scale(loss).backward()
                scaler.step(optimizer)
                scaler.update()
                optimizer.clear_grad()
                total_loss += float(loss.item()) * len(indices)
                seen += len(indices)
                if step % 10 == 0 or step == len(schedule):
                    temp = cool(args.max_temperature)
                if step % 40 == 0 or step == len(schedule):
                    print(json.dumps({"stage":stage,"epoch":epoch,"step":step,"steps":len(schedule),
                        "loss":total_loss/seen,"seconds":round(time.perf_counter()-started,1),"gpu_temperature":temp}),flush=True)
            # Selection is line-level. A small train probe verifies actual learning.
            # Save training state before validation so an evaluation failure cannot lose the epoch.
            paddle.save(model.state_dict(), str(args.output / "latest.pdparams"))
            paddle.save(optimizer.state_dict(), str(args.output / "latest.pdopt"))
            probe = Images(train_rows[:64], encoding, args.line_width, args.height)
            train_metrics = evaluate(model, probe, characters, 8, args.output / "train_probe.json")
            metrics = evaluate(model, line_val, characters, 8, args.output / f"{stage}_{epoch:03d}_val.json")
            record = {"stage":stage,"epoch":epoch,"train_loss":total_loss/seen,"lr":learning_rate,
                      "train_probe_cer":train_metrics["cer"],"validation":metrics,
                      "elapsed_seconds":time.perf_counter()-started}
            history.append(record)
            (args.output / "history.json").write_text(json.dumps(history,indent=2),encoding="utf-8")
            if metrics["cer"] < best:
                best, stale = metrics["cer"], 0
                paddle.save(model.state_dict(), str(args.output / "best.pdparams"))
                (args.output / "best_metrics.json").write_text(json.dumps(record,indent=2),encoding="utf-8")
            elif stage == "line":
                stale += 1
            print("EPOCH " + json.dumps(record), flush=True)
            if stage == "line" and stale >= args.patience:
                break
    result = {"status":"completed", "best_line_validation_cer":best,
              "epochs_completed":len(history),"llm":False,"decoder":"greedy CTC",
              "official_test_evaluated":False,"checkpoint":str(args.output / "best.pdparams")}
    (args.output / "result.json").write_text(json.dumps(result,indent=2),encoding="utf-8")
    print("RESULT " + json.dumps(result),flush=True)


if __name__ == "__main__":
    main()
