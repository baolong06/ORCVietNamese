"""Verify the public OCR adapter keeps a usable result when LLM is unavailable."""

import tempfile
import os
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

from PIL import Image

import server
import inference


class ServerCorrectionTests(unittest.TestCase):
    def test_vietnamese_subprocess_output_survives_windows_legacy_encoding(self):
        with tempfile.TemporaryDirectory() as tmp:
            tools = Path(tmp) / "tools"
            tools.mkdir()
            (tools / "infer_rec.py").write_text(
                "print('result: chữ Việt\\t0.9')\n", encoding="utf-8")
            with patch.object(inference, "PADDLEOCR_DIR", tmp), \
                 patch.object(inference, "PADDLEOCR_PYTHON", sys.executable), \
                 patch.dict(os.environ, {"PYTHONIOENCODING": "cp1252"}):
                rows, _, raw = inference.run_inference("unused.png", "CRNN (High Speed)")
            self.assertEqual(rows, [{"text": "chữ Việt", "conf": 0.9}])
            self.assertIn("chữ Việt", raw)

    def test_correction_uses_original_image_and_keeps_ocr_and_latency(self):
        image = Image.new("RGB", (128, 64), (200, 210, 220))
        rows = [{"text": "bản OCR", "conf": 0.8}]
        correction = {"status": "error", "text": None, "message": "API unavailable"}
        with tempfile.TemporaryDirectory() as tmp:
            with patch.object(server, "TEMP_DIR", tmp), \
                 patch.object(server, "MODEL_MAP", inference.LEGACY_MODEL_MAP), \
                 patch.object(server, "adaptive_preprocess_for_ocr", return_value=Image.new("RGB", (128, 64), "white")), \
                 patch.object(server, "run_inference", return_value=(rows, 1.25, "ocr logs")), \
                 patch.object(server, "correct_ocr", return_value=correction) as correct:
                response = server.infer(image, "SVTR (High Accuracy)", True, True)
                self.assertTrue(response["ok"])
                self.assertEqual(response["results"], rows)
                self.assertEqual(response["elapsed"], 1.25)
                self.assertEqual(response["llm"], correction)
                self.assertEqual(correct.call_args.args[0].getpixel((0, 0)), (200, 210, 220))
                self.assertTrue(correct.call_args.args[2])
            self.assertEqual(list(Path(tmp).glob("*.png")), [])

    def test_legacy_three_argument_calls_leave_llm_disabled(self):
        with tempfile.TemporaryDirectory() as tmp:
            with patch.object(server, "TEMP_DIR", tmp), \
                 patch.object(server, "run_inference", return_value=([{"text": "chữ", "conf": None}], 1, "")), \
                 patch.object(server, "correct_ocr", return_value={"status": "disabled"}) as correct:
                self.assertTrue(server.infer(Image.new("RGB", (100, 40), "white"), "HTR cải tiến", False)["ok"])
                self.assertFalse(correct.call_args.args[2])

    def test_new_model_receives_original_uploaded_bytes_and_worker_preview(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "uploaded.jpg"
            Image.new("RGB", (128, 64), (200, 210, 220)).save(path)
            source = path.read_bytes()
            preview = "data:image/png;base64,worker-input"
            def recognize(image_path, model):
                self.assertEqual(Path(image_path).read_bytes(), source)
                return [{"text": "chữ Việt", "conf": None, "input_preview": preview}], 1., ""
            with patch.object(server, "run_inference", side_effect=recognize), \
                 patch.object(server, "adaptive_preprocess_for_ocr") as adaptive, \
                 patch.object(server, "safe_crop_text_band") as crop:
                response = server.infer(str(path), "HTR cải tiến", True, False)
            self.assertTrue(response["ok"])
            self.assertEqual(response["processed_image"], preview)
            self.assertTrue(response["preprocessed"])
            self.assertTrue(path.exists())
            adaptive.assert_not_called()
            crop.assert_not_called()

    def test_legacy_model_is_not_exposed_on_web(self):
        response = server.infer(Image.new("RGB", (100, 40), "white"), "SVTR (High Accuracy)", False)
        self.assertFalse(response["ok"])
        self.assertIn("Unknown model", response["error"])


if __name__ == "__main__":
    unittest.main()
