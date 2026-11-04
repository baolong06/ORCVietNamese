"""Reproducible Paddle SVTR continuation and corpus CER/WER evaluation.

Input manifests are UTF-8, headerless absolute-image-path<TAB>NFC-label.
Only --val participates in checkpoint selection. Test evaluation is explicit.
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import math
import os
from pathlib import Path
import random
import sys
import time
import unicodedata

CROP_BAND = False
SAFE_CROP_BAND = False

# Paddle GPU wheels on Windows install CUDA DLLs outside the default DLL path.
_dll_handles = []
for base in [Path(sys.prefix) / "Lib/site-packages/nvidia"]:
    if base.exists():
        for folder in base.glob("*/bin"):
            os.environ["PATH"] = str(folder) + os.pathsep + os.environ["PATH"]
            if hasattr(os, "add_dll_directory"):
                _dll_handles.append(os.add_dll_directory(str(folder)))

import cv2
import numpy as np
import paddle
import yaml
from rapidfuzz.distance import Levenshtein


def read_manifest(path):
    rows = []
    for line in Path(path).read_text(encoding="utf-8-sig").splitlines():
        image, text = line.split("\t", 1)
        text = unicodedata.normalize("NFC", text)
        if not text or not Path(image).is_file():
            raise ValueError(f"Invalid sample: {image}")
        rows.append((image, text))
    return rows


def load_image(path, augment=False):
    image = cv2.imdecode(np.fromfile(path, dtype=np.uint8), cv2.IMREAD_COLOR)
    if image is None:
        raise ValueError(f"Unreadable image: {path}")
    if CROP_BAND or SAFE_CROP_BAND:
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        _, ink = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
        # Ignore isolated edge noise without eroding small Vietnamese accents.
        row_ink = (ink > 0).sum(axis=1)
        active = np.flatnonzero(row_ink >= max(3, image.shape[1] * .002))
        if len(active):
            top, bottom = int(active[0]), int(active[-1]) + 1
            if SAFE_CROP_BAND:
                mask = (row_ink >= max(3, image.shape[1] * .002)).astype(np.uint8)
                mask = cv2.morphologyEx(mask[:, None], cv2.MORPH_CLOSE,
                                       np.ones((max(3, round(image.shape[0]*.025)), 1), np.uint8))[:, 0]
                edges = np.diff(np.r_[0, mask, 0].astype(np.int32))
                bands = list(zip(np.flatnonzero(edges == 1), np.flatnonzero(edges == -1)))
                top, bottom = max(bands, key=lambda pair: row_ink[pair[0]:pair[1]].sum())
            margin = max(4, round((bottom - top) * .12))
            top, bottom = max(0, top-margin), min(image.shape[0], bottom+margin)
            retained = row_ink[top:bottom].sum() / max(1, row_ink.sum())
            if not SAFE_CROP_BAND or ((bottom-top)/image.shape[0] < .6 and retained >= .98):
                image = image[top:bottom]
    if augment:
        # Preserve small accent marks: photometric variation only, no erase/blur.
        image = np.clip(image.astype(np.float32) * random.uniform(.9, 1.1)
                        + random.uniform(-8, 8), 0, 255).astype(np.uint8)
    height, width = image.shape[:2]
    resized_width = min(800, math.ceil(48 * width / height))
    image = cv2.resize(image, (resized_width, 48)).astype(np.float32)
    image = image.transpose(2, 0, 1) / 127.5 - 1
    padded = np.zeros((3, 48, 800), dtype=np.float32)
    padded[:, :, :resized_width] = image
    return padded


def decode(probs, characters):
    ids = probs.argmax(-1)
    texts = []
    for row in ids:
        kept = [int(c) for i, c in enumerate(row)
                if c != 0 and (i == 0 or c != row[i - 1])]
        texts.append(unicodedata.normalize("NFC", "".join(characters[c] for c in kept)))
    return texts


def evaluate(model, rows, characters, batch_size, output):
    model.eval()
    errors_c = errors_w = chars = words = exact = 0
    predictions = []
    started = time.perf_counter()
    with paddle.no_grad():
        for start in range(0, len(rows), batch_size):
            batch = rows[start:start + batch_size]
            images = paddle.to_tensor(np.stack([load_image(p) for p, _ in batch]))
            predicted = decode(model(images).numpy(), characters)
            for (path, target), pred in zip(batch, predicted):
                ec = Levenshtein.distance(target, pred)
                ew = Levenshtein.distance(target.split(), pred.split())
                errors_c += ec
                errors_w += ew
                chars += len(target)
                words += len(target.split())
                exact += target == pred
                predictions.append(dict(image=path, target=target, prediction=pred,
                                        character_errors=ec, word_errors=ew))
            if start % (batch_size * 20) == 0:
                print(f"eval {start + len(batch)}/{len(rows)}", flush=True)
    metrics = dict(samples=len(rows), cer=errors_c / max(chars, 1),
                   wer=errors_w / max(words, 1), exact_match=exact / len(rows),
                   character_errors=errors_c, reference_characters=chars,
                   word_errors=errors_w, reference_words=words,
                   elapsed_seconds=time.perf_counter() - started)
    Path(output).write_text(json.dumps(dict(metrics=metrics, predictions=predictions),
                                      ensure_ascii=False, indent=2), encoding="utf-8")
    return metrics


def main():
    global CROP_BAND, SAFE_CROP_BAND
    parser = argparse.ArgumentParser()
    parser.add_argument("--paddleocr", required=True)
    parser.add_argument("--config", required=True)
    parser.add_argument("--dict", required=True)
    parser.add_argument("--checkpoint", required=True)
    parser.add_argument("--train")
    parser.add_argument("--val", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--epochs", type=int, default=5)
    parser.add_argument("--batch-size", type=int, default=2)
    parser.add_argument("--accumulate", type=int, default=4)
    parser.add_argument("--eval-batch-size", type=int, default=8)
    parser.add_argument("--lr", type=float, default=1e-5)
    parser.add_argument("--seed", type=int, default=2026)
    parser.add_argument("--limit-train", type=int)
    parser.add_argument("--eval-only", action="store_true")
    parser.add_argument("--device", default="gpu:0")
    parser.add_argument("--patience", type=int, default=2)
    parser.add_argument("--crop-band", action="store_true")
    parser.add_argument("--safe-crop-band", action="store_true")
    parser.add_argument("--freeze-backbone", action="store_true",
                        help="Train the neck and head while preserving the pretrained backbone")
    parser.add_argument("--amp", action="store_true", help="Use Paddle O1 float16 mixed precision on GPU")
    args = parser.parse_args()
    CROP_BAND = args.crop_band
    SAFE_CROP_BAND = args.safe_crop_band
    output = Path(args.output)
    output.mkdir(parents=True, exist_ok=True)
    random.seed(args.seed)
    np.random.seed(args.seed)
    paddle.seed(args.seed)
    paddle.set_device(args.device)
    sys.path.insert(0, args.paddleocr)
    from ppocr.modeling.architectures import build_model
    config = yaml.safe_load(Path(args.config).read_text(encoding="utf-8-sig"))
    characters = ["blank"] + Path(args.dict).read_text(encoding="utf-8").splitlines() + [" "]
    encoding = {c: i for i, c in enumerate(characters)}
    architecture = copy.deepcopy(config["Architecture"])
    architecture["Head"]["out_channels"] = len(characters)
    model = build_model(architecture)
    state = paddle.load(args.checkpoint + ".pdparams")
    mismatched = [key for key, value in model.state_dict().items()
                  if key not in state or list(value.shape) != list(state[key].shape)]
    if mismatched:
        raise ValueError(f"Checkpoint incompatible: {mismatched}")
    model.set_state_dict(state)
    if args.freeze_backbone:
        for parameter in model.backbone.parameters():
            parameter.stop_gradient = True
    val = read_manifest(args.val)
    provenance = dict(arguments=vars(args), paddle=paddle.__version__,
                      classes=len(characters),
                      checkpoint_sha256=hashlib.sha256(Path(args.checkpoint + ".pdparams").read_bytes()).hexdigest(),
                      val_sha256=hashlib.sha256(Path(args.val).read_bytes()).hexdigest(),
                      limitation="Initialization used original UIT train; new val is development data, not unseen held-out data.")
    if args.train:
        provenance["train_sha256"] = hashlib.sha256(Path(args.train).read_bytes()).hexdigest()
    (output / "provenance.json").write_text(json.dumps(provenance, indent=2), encoding="utf-8")
    baseline = evaluate(model, val, characters, args.eval_batch_size, output / "baseline_val.json")
    print("BASELINE " + json.dumps(baseline), flush=True)
    if args.eval_only:
        return
    train = read_manifest(args.train)
    if args.limit_train:
        random.shuffle(train)
        train = train[:args.limit_train]
    for path, label in train:
        if set(label) - set(encoding):
            raise ValueError(f"OOV label: {path}")
        if len(label) + sum(a == b for a, b in zip(label, label[1:])) > 200:
            raise ValueError(f"CTC infeasible label: {path}")
    optimizer = paddle.optimizer.AdamW(learning_rate=args.lr, parameters=model.parameters(),
                                      weight_decay=.01, grad_clip=paddle.nn.ClipGradByGlobalNorm(5.))
    ctc = paddle.nn.CTCLoss(blank=0, reduction="none")
    scaler = paddle.amp.GradScaler(enable=args.amp, init_loss_scaling=1024.0)
    best = baseline["cer"]
    history = []
    stale_epochs = 0
    for epoch in range(1, args.epochs + 1):
        model.train()
        if args.freeze_backbone:
            model.backbone.eval()
        random.shuffle(train)
        optimizer.clear_grad()
        losses = []
        start_time = time.perf_counter()
        steps = math.ceil(len(train) / args.batch_size)
        for step, start in enumerate(range(0, len(train), args.batch_size), 1):
            batch = train[start:start + args.batch_size]
            images = paddle.to_tensor(np.stack([load_image(p, True) for p, _ in batch]))
            lengths = np.array([len(t) for _, t in batch], dtype="int64")
            labels = np.zeros((len(batch), int(lengths.max())), dtype="int32")
            for i, (_, target) in enumerate(batch):
                labels[i, :len(target)] = [encoding[c] for c in target]
            with paddle.amp.auto_cast(enable=args.amp, level="O1", dtype="float16"):
                logits = model(images)
                loss = ctc(logits.transpose([1, 0, 2]), paddle.to_tensor(labels),
                           paddle.to_tensor([logits.shape[1]] * len(batch), dtype="int64", place=paddle.CPUPlace()),
                           paddle.to_tensor(lengths)).mean()
            if not bool(paddle.isfinite(loss).item()):
                raise FloatingPointError(f"Nonfinite loss epoch={epoch} step={step}")
            losses.append(float(loss.item()))
            scaler.scale(loss / args.accumulate).backward()
            if step % args.accumulate == 0 or step == steps:
                if step == args.accumulate and epoch == 1 and not args.amp:
                    gradients = [p.grad for p in model.parameters() if p.grad is not None]
                    if not all(bool(paddle.all(paddle.isfinite(g)).item()) for g in gradients):
                        raise FloatingPointError("Nonfinite gradient")
                    print("GRADIENTS " + json.dumps(dict(tensors=len(gradients),
                        norm=float(paddle.sqrt(sum(paddle.sum(g*g) for g in gradients)).item()))), flush=True)
                scaler.step(optimizer)
                scaler.update()
                optimizer.clear_grad()
            if step % 25 == 0 or step == steps:
                print(f"epoch={epoch} step={step}/{steps} loss={np.mean(losses[-25:]):.4f} seconds={time.perf_counter()-start_time:.1f}", flush=True)
        metrics = evaluate(model, val, characters, args.eval_batch_size, output / f"epoch_{epoch}_val.json")
        record = dict(epoch=epoch, mean_train_loss=float(np.mean(losses)), **metrics)
        history.append(record)
        if metrics["cer"] < best:
            best = metrics["cer"]
            stale_epochs = 0
            paddle.save(model.state_dict(), str(output / "best_cer.pdparams"))
            (output / "best_metrics.json").write_text(json.dumps(record, indent=2), encoding="utf-8")
        else:
            stale_epochs += 1
        paddle.save(model.state_dict(), str(output / "latest.pdparams"))
        paddle.save(optimizer.state_dict(), str(output / "latest.pdopt"))
        (output / "history.json").write_text(json.dumps(history, indent=2), encoding="utf-8")
        print("EPOCH " + json.dumps(record), flush=True)
        if stale_epochs >= args.patience:
            print(f"Early stop after {stale_epochs} epochs without lower development CER", flush=True)
            break


if __name__ == "__main__":
    main()
