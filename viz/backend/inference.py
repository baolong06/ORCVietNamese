"""Inference and preprocessing for the Vietnamese Handwriting OCR web demo."""

import subprocess, sys, os, re, time, json
import cv2
import numpy as np
from pathlib import Path
from PIL import Image
from ocr_comparison import available_models

REPO_ROOT = Path(__file__).resolve().parents[2]
HTR_RUN_DIR = os.environ.get("HTR_RUN_DIR", str(REPO_ROOT / "models/context-htr-epoch58"))
HTR_PYTHON = os.environ.get("HTR_PYTHON", os.environ.get("PADDLEOCR_PYTHON", sys.executable))
HTR_CHECKPOINT_SHA256 = os.environ.get("HTR_CHECKPOINT_SHA256", "8e5bb02604a838fb8d9b09103e4eb1e854ef8759f70a2d6f697435b89cbefb2b")

# Configuration Constants
PADDLEOCR_DIR = os.environ.get('PADDLEOCR_DIR', '/kaggle/working/PaddleOCR')
PADDLEOCR_PYTHON = os.environ.get('PADDLEOCR_PYTHON', sys.executable)
SVTR_LM = os.environ.get('SVTR_LM', str(Path(__file__).with_name('decoder_lm.json')))
WORK_DIR      = os.environ.get('WORK_DIR', '/kaggle/working')
DICT_PATH     = os.environ.get('DICT_PATH', '/kaggle/working/vietnamese_dict.txt')
SVTR_CKPT     = os.environ.get('SVTR_CKPT', '/kaggle/input/models/thoandanh/svtr-vietnamese-handwriten/pytorch/default/1/SVTR/Stage2/best_accuracy/best_accuracy')
CRNN_CKPT     = os.environ.get('CRNN_CKPT', '/kaggle/input/models/thoandanh/crnn-vietnamese-handwriten/pytorch/default/1/CRNN/Stage2/best_accuracy')
SVTR_CFG      = os.environ.get('SVTR_CFG', '/kaggle/working/rec_svtr_stage2.yml')
CRNN_CFG      = os.environ.get('CRNN_CFG', '/kaggle/working/rec_crnn_stage2.yml')
TEMP_DIR      = os.environ.get('TEMP_DIR', '/kaggle/working/temp_infer')

LEGACY_MODEL_MAP = {
    "SVTR (High Accuracy)": {
        "ckpt": SVTR_CKPT, "cfg": SVTR_CFG, "shape": "3,48,800", "algo": "SVTR",
    },
    "CRNN (High Speed)": {
        "ckpt": CRNN_CKPT, "cfg": CRNN_CFG, "shape": "3,32,960", "algo": "CRNN",
    },
}

MODEL_MAP = {
    "HTR cải tiến": {"algo": "HTR cải tiến", "type": "context_htr_v1",
                    "shape": "1,80,1536", "epoch": 58},
}


def htr_status() -> dict:
    refresh_model_map()
    current = next((bundle for bundle in MODEL_MAP.values() if bundle.get('visual_only')),None)
    if current:
        return {'model':current['algo'],'model_type':current['type'],'epoch':current['epoch'],
                'configured':True,'full_corpus':True,'checkpoint_sha256':current['checkpoint_sha256']}
    root = Path(HTR_RUN_DIR)
    return {"model": "HTR cải tiến", "epoch": 58,
            "configured": (root / "best.pdparams").is_file() and (root / "provenance.json").is_file(),
            "checkpoint_sha256": HTR_CHECKPOINT_SHA256}


def refresh_model_map():
    current = available_models()
    if current:
        MODEL_MAP.clear()
        MODEL_MAP.update(current)
        return
    MODEL_MAP.update(current)
    for key in list(MODEL_MAP):
        if MODEL_MAP[key].get('visual_only') and key not in current:
            del MODEL_MAP[key]


def run_htr(img_path: str, bundle=None, input_unit='line') -> tuple[list, float, str]:
    root = Path(bundle['run_dir'] if bundle else HTR_RUN_DIR)
    expected_sha256 = bundle['checkpoint_sha256'] if bundle else HTR_CHECKPOINT_SHA256
    if not (root / "best.pdparams").is_file() or not (root / "provenance.json").is_file():
        raise RuntimeError("Thiếu checkpoint HTR mới. Cấu hình HTR_RUN_DIR chứa best.pdparams và provenance.json.")
    cmd = [HTR_PYTHON, str(REPO_ROOT / "training/infer_htr.py"),
           "--run", str(root), "--image", str(Path(img_path).resolve()),
           "--json-marker", "--include-preview", "--expected-checkpoint-sha256", expected_sha256]
    cmd+=['--unit',input_unit]
    if not bundle or (bundle.get('supports_llm') and input_unit!='paragraph'):
        cmd.append('--visual-candidates')
    started = time.perf_counter()
    proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace",
        env={**os.environ, "PYTHONIOENCODING": "utf-8"}, cwd=str(REPO_ROOT), timeout=120)
    elapsed = time.perf_counter() - started
    raw = proc.stdout + proc.stderr
    if proc.returncode:
        raise RuntimeError(f"HTR inference failed (exit {proc.returncode}): {raw[-3000:]}")
    payloads = [line[len("OCR_RESULT_JSON="):] for line in proc.stdout.splitlines()
                if line.startswith("OCR_RESULT_JSON=")]
    if len(payloads) != 1:
        raise RuntimeError("Missing or duplicated HTR result")
    result = json.loads(payloads[0])
    if not isinstance(result.get("text"), str) or result.get("checkpoint_sha256") != expected_sha256:
        raise RuntimeError("Invalid HTR result or checkpoint identity")
    result["conf"] = None
    logs = "\n".join(line for line in proc.stdout.splitlines() if not line.startswith("OCR_RESULT_JSON=")) + proc.stderr
    return [result], elapsed, logs


def safe_crop_text_band(image: Image.Image) -> Image.Image:
    """Trim broad vertical margins only when almost all detected ink stays inside."""
    rgb = image.convert("RGB")
    pixels = np.asarray(rgb)
    gray = cv2.cvtColor(pixels, cv2.COLOR_RGB2GRAY)
    _, ink = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
    row_ink = (ink > 0).sum(axis=1)
    threshold = max(3, pixels.shape[1] * 0.002)
    mask = (row_ink >= threshold).astype(np.uint8)
    if not mask.any():
        return rgb
    kernel_height = max(3, round(pixels.shape[0] * 0.025))
    mask = cv2.morphologyEx(mask[:, None], cv2.MORPH_CLOSE,
                            np.ones((kernel_height, 1), np.uint8))[:, 0]
    edges = np.diff(np.r_[0, mask, 0].astype(np.int32))
    bands = list(zip(np.flatnonzero(edges == 1), np.flatnonzero(edges == -1)))
    if not bands:
        return rgb
    top, bottom = max(bands, key=lambda pair: row_ink[pair[0]:pair[1]].sum())
    margin = max(4, round((bottom - top) * 0.12))
    top = max(0, top - margin)
    bottom = min(pixels.shape[0], bottom + margin)
    retained = row_ink[top:bottom].sum() / max(1, row_ink.sum())
    if (bottom - top) / pixels.shape[0] >= 0.6 or retained < 0.98:
        return rgb
    return rgb.crop((0, int(top), rgb.width, int(bottom)))

# Image Preprocessing Helper
def adaptive_crop_text_region(img_cv: np.ndarray, base_pad_ratio: float = 0.15, trim_ratio: float = 0.02) -> np.ndarray:
    img_h, img_w = img_cv.shape[:2]

    gray = cv2.cvtColor(img_cv, cv2.COLOR_BGR2GRAY)
    _, thresh = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
    kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (3, 3))
    thresh_clean = cv2.morphologyEx(thresh, cv2.MORPH_OPEN, kernel, iterations=1)

    # Gọt bớt (trim) viền ảnh trước khi lấy bounding box để xoá nhiễu camera
    trim_x = int(img_w * trim_ratio)
    trim_y = int(img_h * trim_ratio)
    if trim_y > 0 and trim_x > 0:
        thresh_clean[0:trim_y, :] = 0
        thresh_clean[-trim_y:, :] = 0
        thresh_clean[:, 0:trim_x] = 0
        thresh_clean[:, -trim_x:] = 0

    coords = cv2.findNonZero(thresh_clean)
    if coords is None: return img_cv

    x, y, w, h = cv2.boundingRect(coords)

    # Thuật toán padding đồng bộ dựa hoàn toàn vào chiều cao (Height-based Strategy)
    pad_y = int(h * base_pad_ratio)
    pad_x = int(h * base_pad_ratio)

    x1, y1 = max(0, x - pad_x), max(0, y - pad_y)
    x2, y2 = min(img_w, x + w + pad_x), min(img_h, y + h + pad_y)
    return img_cv[y1:y2, x1:x2]

def adaptive_preprocess_for_ocr(img_pil: Image.Image) -> Image.Image:
    img_cv = np.array(img_pil)
    if len(img_cv.shape) == 3 and img_cv.shape[2] == 4:
        img_cv = cv2.cvtColor(img_cv, cv2.COLOR_RGBA2BGR)
    elif len(img_cv.shape) == 3 and img_cv.shape[2] == 3:
        img_cv = cv2.cvtColor(img_cv, cv2.COLOR_RGB2BGR)

    # 1. Chuyển sang Grayscale
    gray = cv2.cvtColor(img_cv, cv2.COLOR_BGR2GRAY)

    # 2. Denoise TRƯỚC khi xử lý tương phản
    gray = cv2.fastNlMeansDenoising(gray, h=10)

    # 3. Illumination Normalization (Khử nền loang lổ)
    bg_kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (15, 15))
    background = cv2.morphologyEx(gray, cv2.MORPH_DILATE, bg_kernel)

    diff = cv2.absdiff(background, gray)
    normalized = 255 - diff

    # 4. Tăng tương phản nhẹ nhàng
    result = cv2.normalize(normalized, None, alpha=0, beta=255, norm_type=cv2.NORM_MINMAX)

    # Định dạng lại BGR giả để tương thích API của hàm crop
    result_bgr = cv2.cvtColor(result, cv2.COLOR_GRAY2BGR)

    # 5. Cắt vùng chữ (Lúc này background đã trắng sạch 100%, OTSU sẽ cắt chính xác nét chữ đen)
    cropped_bgr = adaptive_crop_text_region(result_bgr, base_pad_ratio=0.15)

    return Image.fromarray(cv2.cvtColor(cropped_bgr, cv2.COLOR_BGR2RGB))

# Inference Output Parsing Helper
def parse_infer_output(raw: str) -> list[dict]:
    results = []
    for line in raw.splitlines():
        m = re.search(r"result:\s+(.*?)\t([0-9]+\.[0-9]+)", line)
        if not m:
            m = re.search(r"Predicts of.*?:.*?'(.*?)'.*?([0-9]+\.[0-9]+)", line)
        if not m:
            m = re.search(r"\t\['(.*?)'.*?([0-9]+\.[0-9]+)", line)

        if m:
            text = m.group(1).strip()
            conf = float(m.group(2))
            if text:
                results.append({"text": text, "conf": conf})
    return results

# Inference Process Wrapper
def run_inference(img_path: str, model_key: str, input_unit='line') -> tuple[list, float, str]:
    if model_key in MODEL_MAP:
        return run_htr(img_path, MODEL_MAP[model_key] if MODEL_MAP[model_key].get('visual_only') else None,input_unit)
    # Retained for offline comparisons; the web API exposes only MODEL_MAP.
    model = LEGACY_MODEL_MAP[model_key]
    use_beam = model["algo"] == "SVTR" and os.environ.get("SVTR_DECODER", "beam") == "beam"
    if use_beam:
        cmd = [
            PADDLEOCR_PYTHON, str(Path(__file__).with_name("beam_infer.py")),
            "--paddleocr", PADDLEOCR_DIR, "--config", model["cfg"],
            "--dictionary", DICT_PATH, "--checkpoint", model["ckpt"],
            "--image", img_path, "--lm", SVTR_LM,
        ]
    else:
        cmd = [
            PADDLEOCR_PYTHON,
            "tools/infer_rec.py",
            "-c", model["cfg"],
            "-o",
            f"Global.pretrained_model={model['ckpt']}",
            f"Global.infer_img={img_path}",
            f"Global.character_dict_path={DICT_PATH}",
            f"Global.use_space_char=True",
            f"Global.rec_image_shape={model['shape']}",
        ]
    t0 = time.time()
    proc = subprocess.run(
        cmd, capture_output=True, text=True,
        encoding="utf-8", errors="replace",
        env={**os.environ, "PYTHONIOENCODING": "utf-8"},
        cwd=PADDLEOCR_DIR, timeout=120
    )
    elapsed = time.time() - t0
    raw = proc.stdout + proc.stderr
    if proc.returncode != 0:
        raise RuntimeError(f"PaddleOCR inference failed (exit {proc.returncode}): {raw[-3000:]}")
    if use_beam:
        payloads = [line.removeprefix("OCR_RESULT_JSON=") for line in proc.stdout.splitlines()
                    if line.startswith("OCR_RESULT_JSON=")]
        if len(payloads) != 1:
            raise RuntimeError(f"Missing SVTR decoder result: {raw[-3000:]}")
        results = [json.loads(payloads[0])]
    else:
        results = parse_infer_output(raw)
    return results, elapsed, raw
