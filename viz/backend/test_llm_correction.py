"""Offline boundary tests: no API credentials or network access required."""

import base64
import copy
import io
import json
import os
import unittest
from unittest.mock import patch

import httpx
from PIL import Image

from llm_correction import correct_ocr


class CorrectionTests(unittest.TestCase):
    def setUp(self):
        self.env = patch.dict(os.environ, {
            "OCR_LLM_PROVIDER": "anthropic", "OCR_LLM_BASE_URL": "https://test.invalid",
            "OCR_LLM_MODEL": "vision-test", "OCR_LLM_API_KEY": "test-key",
        }, clear=True)
        self.env.start()
        self.addCleanup(self.env.stop)
        self.image = Image.new("RGB", (800, 100), (230, 240, 250))
        self.rows = [{"text": "khắc phục tình trạng quan liêu, cửa quyền, hách lịch", "conf": None}]

    def reply(self, text=None, uncertain=None):
        content = json.dumps({"text": text or self.rows[0]["text"], "uncertain_spans": uncertain or []}, ensure_ascii=False)
        return {"stop_reason": "end_turn", "content": [{"type": "text", "text": content}]}

    def run_with_response(self, data, status=200, error=None):
        request = httpx.Request("POST", "https://test.invalid/v1/messages")
        with patch("llm_correction.httpx.Client") as factory:
            post = factory.return_value.__enter__.return_value.post
            if error:
                post.side_effect = error
            else:
                post.return_value = httpx.Response(status, json=data, request=request)
            result = correct_ocr(self.image, self.rows, True)
            return result, post

    def test_image_grounded_correction_keeps_original_and_reports_changes(self):
        original = copy.deepcopy(self.rows)
        corrected = self.rows[0]["text"].replace("lịch", "dịch")
        result, post = self.run_with_response(self.reply(corrected))
        self.assertEqual(self.rows, original)
        self.assertEqual(result["status"], "applied")
        self.assertEqual(result["text"], corrected)
        self.assertEqual(result["changes"], [{"before": "lịch", "after": "dịch"}])
        payload = post.call_args.kwargs["json"]
        self.assertIn(original[0]["text"], payload["messages"][0]["content"][1]["text"])
        encoded = payload["messages"][0]["content"][0]["source"]["data"]
        sent_image = Image.open(io.BytesIO(base64.b64decode(encoded)))
        self.assertEqual(sent_image.getpixel((0, 0)), (230, 240, 250))

    def test_disabled_or_missing_config_makes_no_network_call(self):
        with patch("llm_correction.httpx.Client") as client:
            self.assertEqual(correct_ocr(self.image, self.rows, False)["status"], "disabled")
            with patch.dict(os.environ, {"OCR_LLM_API_KEY": ""}):
                self.assertEqual(correct_ocr(self.image, self.rows, True)["status"], "unconfigured")
            self.assertEqual(correct_ocr(self.image, [], True)["status"], "skipped")
            client.assert_not_called()

    def test_api_failures_do_not_discard_ocr_or_leak_provider_details(self):
        for status in (401, 429, 500, 307):
            with self.subTest(status=status):
                result, _ = self.run_with_response({"error": "SECRET_PROVIDER_DETAILS"}, status)
                self.assertEqual(result["status"], "error")
                self.assertIsNone(result["text"])
                self.assertNotIn("SECRET", result["message"])
        for exc in (httpx.ReadTimeout("secret URL"), httpx.ConnectError("secret URL")):
            result, _ = self.run_with_response({}, error=exc)
            self.assertEqual(result["status"], "error")
            self.assertNotIn("secret", result["message"])

    def test_unusable_or_truncated_answers_are_not_presented_as_corrections(self):
        for data in ({}, {"content": []}, self.reply(uncertain=["không tồn tại"]),
                     {"stop_reason": "max_tokens", "content": self.reply()["content"]},
                     {"stop_reason": "end_turn", "content": [{"type": "text", "text": "Không đọc được"}]}):
            with self.subTest(data=data):
                result, _ = self.run_with_response(data)
                self.assertEqual(result["status"], "error")
                self.assertIsNone(result["text"])

    def test_large_rewrite_is_rejected(self):
        result, _ = self.run_with_response(self.reply("Hôm nay trời đẹp, chúng ta hãy đi chơi ở công viên vào buổi chiều."))
        self.assertEqual(result["status"], "rejected")
        self.assertIsNone(result["text"])

    def test_uncertainty_and_unchanged_text_are_explicit(self):
        result, _ = self.run_with_response(self.reply(uncertain=["lịch"]))
        self.assertEqual(result["status"], "unchanged")
        self.assertEqual(result["uncertain_spans"], ["lịch"])
        self.assertEqual(result["changes"], [])

    def test_openai_compatible_image_request_and_reply(self):
        with patch.dict(os.environ, {"OCR_LLM_PROVIDER": "openai", "OCR_LLM_BASE_URL": "https://test.invalid/v1"}):
            result, post = self.run_with_response({"choices": [{"finish_reason": "stop", "message": {
                "content": json.dumps({"text": self.rows[0]["text"], "uncertain_spans": []})}}]})
        self.assertEqual(result["status"], "unchanged")
        self.assertEqual(post.call_args.args[0], "https://test.invalid/v1/chat/completions")
        self.assertTrue(post.call_args.kwargs["json"]["messages"][1]["content"][0]["image_url"]["url"].startswith("data:image/png;base64,"))


if __name__ == "__main__":
    unittest.main()
