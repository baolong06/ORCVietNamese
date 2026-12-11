"""Gradio + FastAPI server for the Vietnamese Handwriting OCR pipeline.

One file, two modes:

  Mode A (local dev, 2 processes):
      python viz/backend/server.py
      → Gradio API at  http://localhost:7860/gradio
      → Vite SPA at    http://localhost:5173  (started separately)

  Mode B (notebook, 1 process, 1 URL):
      GRADIO_SHARE=1 python viz/backend/server.py
      → SPA + Gradio API behind a single  *.gradio.live  tunnel
      → SPA mounted at /   ; Gradio API at /gradio
"""

from __future__ import annotations

import base64
import io
import os
import secrets
import sys
import tempfile
import traceback
from pathlib import Path
from typing import Any

import gradio as gr
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from PIL import Image
from dotenv import load_dotenv

load_dotenv(Path(__file__).with_name(".env"))

from inference import (
    MODEL_MAP,
    TEMP_DIR,
    adaptive_preprocess_for_ocr,
    run_inference,
    safe_crop_text_band,
    htr_status,
    refresh_model_map,
)
from llm_correction import correct_ocr, llm_status
from semantic_retrieval import semantic_status
from ngram_language import ngram_status
from ocr_comparison import comparison_status

# ── Paths & config ──────────────────────────────────────────────────────────
HERE = Path(__file__).resolve().parent
FRONTEND_DIST = (HERE.parent / "frontend" / "dist").resolve()

HOST = os.environ.get("VIZ_HOST", "0.0.0.0")
PORT = int(os.environ.get("VIZ_PORT", "7860"))
SHARE = os.environ.get("GRADIO_SHARE", "").lower() in {"1", "true", "yes"}

# CORS origins for Mode A. Override with VIZ_CORS_ORIGINS="https://foo,https://bar".
_default_origins = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
]
CORS_ORIGINS = [
    o.strip()
    for o in os.environ.get("VIZ_CORS_ORIGINS", ",".join(_default_origins)).split(",")
    if o.strip()
]


# ── Inference adapter for Gradio ────────────────────────────────────────────
def _encode_preview(img: Image.Image, max_w: int = 1000) -> str:
    """Encode the image actually fed to the model as a compact JPEG data URL.

    Downscaled to `max_w` so the response stays small even for phone photos.
    """
    im = img.convert("RGB")
    if im.width > max_w:
        new_h = round(im.height * max_w / im.width)
        im = im.resize((max_w, new_h), Image.Resampling.LANCZOS)
    buf = io.BytesIO()
    im.save(buf, format="JPEG", quality=85)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()


def infer(
    image: Image.Image | str | None,
    model_choice: str,
    use_preprocess: bool,
    use_llm: bool = False,
    input_unit: str = 'line',
) -> dict[str, Any]:
    """Run OCR on one image. Returned dict is what the JS client consumes.

    Shape:
        {
          "ok": bool,
          "results": [{"text": str, "conf": float | None}, ...],
          "elapsed": float,           # OCR seconds only
          "llm": dict,                # separate suggestion/status/latency
          "raw": str,                 # raw stdout+stderr from infer_rec.py
          "model": str,               # algo name (SVTR / CRNN)
          "preprocessed": bool,
          "processed_image": str | None,  # data URL of the image fed to model
          "error": str | None,
        }
    """
    if image is None:
        return {
            "ok": False,
            "results": [],
            "elapsed": 0.0,
            "raw": "",
            "model": "",
            "preprocessed": False,
            "processed_image": None,
            "error": "No image provided.",
        }
    refresh_model_map()
    if model_choice not in MODEL_MAP:
        return {
            "ok": False,
            "results": [],
            "elapsed": 0.0,
            "raw": "",
            "model": "",
            "preprocessed": False,
            "processed_image": None,
            "error": f"Unknown model: {model_choice!r}",
        }
    if input_unit not in ('word','line','paragraph') or (
            input_unit=='paragraph' and MODEL_MAP[model_choice].get('input_pipeline')!='paragraph_row_ctc_v1'):
        return {'ok':False,'results':[],'elapsed':0.,'raw':'','model':model_choice,'preprocessed':False,
                'processed_image':None,'error':'Mô hình này chưa có checkpoint hỗ trợ paragraph. Chọn mô hình full corpus đã hoàn tất.'}

    source_path = Path(image) if isinstance(image, str) else None
    if source_path:
        with Image.open(source_path) as original:
            img_rgb = original.convert("RGB")
    else:
        img_rgb = image.convert("RGB")
    visual_only = MODEL_MAP[model_choice].get('visual_only', False)
    is_htr = MODEL_MAP[model_choice].get("type") == "context_htr_v1" or visual_only
    img_to_save = img_rgb if is_htr else safe_crop_text_band(
        adaptive_preprocess_for_ocr(img_rgb) if use_preprocess else img_rgb)
    processed_preview = _encode_preview(img_to_save)

    tmp_path = None
    try:
        if is_htr and source_path:
            inference_path = str(source_path)
        else:
            os.makedirs(TEMP_DIR, exist_ok=True)
            with tempfile.NamedTemporaryFile(suffix=".png", dir=TEMP_DIR, delete=False) as tmp:
                tmp_path = tmp.name
            img_to_save.save(tmp_path, format="PNG")
            inference_path = tmp_path
        results, elapsed, raw_out = (run_inference(inference_path,model_choice) if input_unit=='line'
                                    else run_inference(inference_path,model_choice,input_unit))
        if is_htr and results:
            processed_preview = results[0].pop("input_preview", processed_preview)
    except Exception as e:
        return {
            "ok": False,
            "results": [],
            "elapsed": 0.0,
            "raw": traceback.format_exc(),
            "model": MODEL_MAP[model_choice]["algo"],
            "preprocessed": bool(use_preprocess),
            "processed_image": processed_preview,
            "error": str(e),
        }
    finally:
        if tmp_path:
            Path(tmp_path).unlink(missing_ok=True)

    supports_llm = MODEL_MAP[model_choice].get('supports_llm', not visual_only)
    correction = correct_ocr(results, bool(use_llm) and supports_llm and input_unit!='paragraph')
    return {
        "ok": True,
        "results": results,
        "elapsed": float(elapsed),
        "llm": correction,
        "raw": raw_out,
        "model": MODEL_MAP[model_choice]["algo"],
        "preprocessed": bool(is_htr or use_preprocess),
        "processed_image": processed_preview,
        "error": None,
    }


# ── Gradio Blocks ───────────────────────────────────────────────────────────
def build_demo() -> gr.Blocks:
    with gr.Blocks(title="Vietnamese Handwriting OCR — API", analytics_enabled=False) as demo:
        gr.Markdown(
            "### Vietnamese Handwriting OCR — Gradio API\n"
            "This Gradio surface exists so the React frontend can call `/gradio` via "
            "`@gradio/client`. The actual UI lives in the React SPA."
        )
        image_in = gr.Image(type="filepath", image_mode=None, label="Image")
        model_in = gr.Dropdown(
            choices=list(MODEL_MAP.keys()),
            value=list(MODEL_MAP.keys())[0],
            label="Model",
            allow_custom_value=True,
        )
        prep_in = gr.Checkbox(value=False, label="Adaptive preprocess", visible=False)
        llm_in = gr.Checkbox(value=False, label="LLM: chỉ gửi văn bản OCR và ngữ cảnh, không gửi ảnh")
        unit_in = gr.Dropdown(choices=['word','line','paragraph'],value='line',label='Image level')
        out = gr.JSON(label="Result")
        btn = gr.Button("Infer")
        btn.click(
            fn=infer,
            inputs=[image_in, model_in, prep_in, llm_in,unit_in],
            outputs=out,
            api_name="infer_unit",
        )
        legacy_btn=gr.Button(visible=False)
        legacy_btn.click(fn=lambda image,model,prep,llm:infer(image,model,prep,llm),
                         inputs=[image_in,model_in,prep_in,llm_in],outputs=out,api_name='infer')
    return demo


# ── FastAPI assembly ────────────────────────────────────────────────────────
def build_app() -> FastAPI:
    refresh_model_map()
    app = FastAPI(title="Vietnamese Handwriting OCR")

    app.add_middleware(
        CORSMiddleware,
        allow_origins=CORS_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.get("/healthz")
    def healthz() -> dict[str, Any]:
        refresh_model_map()
        return {
            "ok": True,
            "models": list(MODEL_MAP.keys()),
            "spa_mounted": FRONTEND_DIST.is_dir(),
            "llm": llm_status(),
            "ocr": htr_status(),
            "semantic_retrieval": semantic_status(),
            "ngram": ngram_status(),
        }

    @app.get("/api/models")
    def models() -> JSONResponse:
        refresh_model_map()
        return JSONResponse(
            {
                "models": [
                    {"key": k, "algo": v["algo"], "shape": v["shape"]}
                    for k, v in MODEL_MAP.items()
                ]
            }
        )

    @app.get('/api/comparison')
    def comparison() -> dict:
        return comparison_status()

    demo = build_demo()
    app = gr.mount_gradio_app(app, demo, path="/gradio")

    # SPA mount comes last so it doesn't shadow /gradio, /healthz, /api/*.
    if FRONTEND_DIST.is_dir():
        app.mount(
            "/",
            StaticFiles(directory=str(FRONTEND_DIST), html=True),
            name="spa",
        )
    else:
        @app.get("/")
        def _root() -> dict[str, Any]:
            return {
                "ok": True,
                "mode": "api-only",
                "hint": (
                    "Frontend dist not found at "
                    f"{FRONTEND_DIST}. Build with `pnpm build` inside viz/frontend "
                    "to enable Mode B, or run `pnpm dev` separately for Mode A."
                ),
                "gradio": "/gradio",
            }

    return app


# ── Optional Gradio share tunnel (Mode B) ───────────────────────────────────
def _maybe_open_tunnel(host: str, port: int) -> str | None:
    """Open a *.gradio.live tunnel that fronts the *whole* FastAPI app.

    Gradio's `setup_tunnel` exposes a local port; since both the SPA (/) and
    the Gradio API (/gradio) live behind that port, a single share URL is
    enough to serve everything.
    """
    if not SHARE:
        return None
    try:
        from gradio import networking  # type: ignore[attr-defined]
    except Exception as e:  # pragma: no cover
        print(f"[viz] Could not import gradio.networking for share tunnel: {e}",
              file=sys.stderr)
        return None

    share_token = secrets.token_urlsafe(32)
    tunnel_host = "127.0.0.1" if host in ("0.0.0.0", "::") else host

    # `setup_tunnel`'s signature has shifted across Gradio versions; try the
    # known shapes in order. All variants return the public URL string.
    last_err: Exception | None = None
    for args in (
        (tunnel_host, port, share_token, None, None),
        (tunnel_host, port, share_token, None),
        (tunnel_host, port, share_token),
    ):
        try:
            return networking.setup_tunnel(*args)  # type: ignore[arg-type]
        except TypeError as e:
            last_err = e
            continue
        except Exception as e:
            print(f"[viz] Tunnel setup failed: {e}", file=sys.stderr)
            return None
    print(f"[viz] Could not call setup_tunnel (last error: {last_err})", file=sys.stderr)
    return None


def main() -> None:
    import uvicorn

    app = build_app()
    share_url = _maybe_open_tunnel(HOST, PORT)

    print("=" * 60)
    print(" Vietnamese Handwriting OCR — viz/")
    print("=" * 60)
    print(f"  Local API     : http://{HOST}:{PORT}/gradio")
    print(f"  Health check  : http://{HOST}:{PORT}/healthz")
    if FRONTEND_DIST.is_dir():
        print(f"  SPA mounted   : http://{HOST}:{PORT}/  (from {FRONTEND_DIST})")
    else:
        print("  SPA mounted   : no  (frontend/dist missing — Mode A)")
    if share_url:
        print(f"  Public tunnel : {share_url}")
        print(f"  SPA (public)  : {share_url}/")
        print(f"  Gradio (pub.) : {share_url}/gradio")
    print("=" * 60, flush=True)

    uvicorn.run(app, host=HOST, port=PORT, log_level="info")


if __name__ == "__main__":
    main()
