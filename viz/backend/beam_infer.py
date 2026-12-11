"""Run the validated SVTR CTC beam decoder in the Paddle GPU environment."""

from __future__ import annotations

import argparse
import copy
import json
import math
import os
from pathlib import Path
import sys


_dll_handles = []
for folder in (Path(sys.prefix) / "Lib/site-packages/nvidia").glob("*/bin"):
    os.environ["PATH"] = str(folder) + os.pathsep + os.environ["PATH"]
    if hasattr(os, "add_dll_directory"):
        _dll_handles.append(os.add_dll_directory(str(folder)))

import cv2
import numpy as np
import paddle
import yaml

from ctc_beam import DecoderLanguageModel, decode_ctc


def prepare_image(path: Path) -> np.ndarray:
    image = cv2.imdecode(np.fromfile(path, dtype=np.uint8), cv2.IMREAD_COLOR)
    if image is None:
        raise ValueError(f"Unreadable image: {path}")
    height, width = image.shape[:2]
    resized_width = min(800, math.ceil(48 * width / height))
    resized = cv2.resize(image, (resized_width, 48)).astype(np.float32)
    normalized = resized.transpose(2, 0, 1) / 127.5 - 1
    padded = np.zeros((3, 48, 800), dtype=np.float32)
    padded[:, :, :resized_width] = normalized
    return padded


def main() -> None:
    parser = argparse.ArgumentParser()
    for name in ("paddleocr", "config", "dictionary", "checkpoint", "image", "lm"):
        parser.add_argument("--" + name, required=True)
    args = parser.parse_args()

    sys.path.insert(0, args.paddleocr)
    from ppocr.modeling.architectures import build_model

    characters = ["blank"] + Path(args.dictionary).read_text(
        encoding="utf-8").splitlines() + [" "]
    architecture = copy.deepcopy(yaml.safe_load(Path(args.config).read_text(
        encoding="utf-8-sig"))["Architecture"])
    architecture["Head"]["out_channels"] = len(characters)
    paddle.set_device("gpu:0")
    model = build_model(architecture)
    model.set_state_dict(paddle.load(args.checkpoint + ".pdparams"))
    model.eval()
    with paddle.no_grad():
        probs = model(paddle.to_tensor(prepare_image(Path(args.image))[None])).numpy()[0]
    lm = DecoderLanguageModel(args.lm, characters)
    text = decode_ctc(probs, lm)
    print("OCR_RESULT_JSON=" + json.dumps({"text": text, "conf": None},
                                          ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
