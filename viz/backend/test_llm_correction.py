"""Verify text-only API boundaries and OCR-supported selection without a live API."""
import copy
import json
import os
import unittest
from unittest.mock import patch

import httpx

from llm_correction import LLMConfig, correct_ocr, llm_status


class CorrectionTests(unittest.TestCase):
    def setUp(self):
        self.env = patch.dict(os.environ, {
            "OCR_LLM_PROVIDER": "anthropic", "OCR_LLM_BASE_URL": "https://test.invalid",
            "OCR_LLM_MODEL": "text-test", "OCR_LLM_API_KEY": "test-key",
        }, clear=True)
        self.env.start()
        self.addCleanup(self.env.stop)
        self.retrieval = patch("llm_correction.retrieve_context", return_value=([], {"status": "disabled"}))
        self.retrieval.start()
        self.addCleanup(self.retrieval.stop)
        self.similarities = patch("llm_correction.candidate_similarities",
                                  side_effect=lambda original, items, contexts: items)
        self.similarities.start()
        self.addCleanup(self.similarities.stop)
        self.ngram = patch("llm_correction.annotate_candidates", side_effect=lambda items: (items, {"status": "disabled"}))
        self.ngram.start()
        self.addCleanup(self.ngram.stop)
        self.rows = [{"text": "khắc phục tình trạng quan liêu, cửa quyền, hách lịch", "conf": None}]

    def add_candidate(self, text, row=0):
        self.rows[row]["visual_candidates"] = [
            {"text": text, "source": "visual_ctc_beam", "ctc_log_probability": -4.2}]

    def reply(self, selections=None, uncertain=None, obj=None):
        if obj is None:
            obj = {"selections": selections if selections is not None else [
                {"line_id": f"line-{i}", "candidate_id": f"line-{i}-c0"}
                for i in range(1, len(self.rows) + 1)], "uncertain_spans": uncertain or []}
        content = json.dumps(obj, ensure_ascii=False)
        if os.getenv("OCR_LLM_PROVIDER", "anthropic") in {"openai", "mistral"}:
            return {"choices": [{"finish_reason": "stop", "message": {"content": content}}]}
        return {"stop_reason": "end_turn", "content": [{"type": "text", "text": content}]}

    def run_with_response(self, data, status=200, error=None):
        request = httpx.Request("POST", "https://test.invalid/v1/messages")
        with patch("llm_correction.httpx.Client") as factory:
            post = factory.return_value.__enter__.return_value.post
            if error:
                post.side_effect = error
            else:
                post.return_value = httpx.Response(status, json=data, request=request)
            result = correct_ocr(self.rows, True)
            self.assertEqual(post.call_count, 1)
            self.assertFalse(factory.call_args.kwargs["follow_redirects"])
            return result, post

    def sent_data(self, post):
        content = post.call_args.kwargs["json"]["messages"][-1]["content"]
        prompt = content if isinstance(content, str) else content[0]["text"]
        return json.loads(prompt.split("\n", 1)[1])

    def test_supported_correction_preserves_raw_ocr_and_reports_changes(self):
        corrected = self.rows[0]["text"].replace("lịch", "dịch")
        self.add_candidate(corrected)
        original = copy.deepcopy(self.rows)
        result, post = self.run_with_response(self.reply([
            {"line_id": "line-1", "candidate_id": "line-1-c1"}]))
        self.assertEqual(self.rows, original)
        self.assertEqual(result["status"], "applied")
        self.assertEqual(result["text"], corrected)
        self.assertEqual(result["changes"], [{"before": "lịch", "after": "dịch"}])
        self.assertEqual(self.sent_data(post)["lines"][0]["candidates"][1]["ctc_log_probability"], -4.2)
        self.assertEqual(result["input_mode"], "text_only")
        self.assertFalse(result["images_sent"])

    def test_no_images_paths_or_extra_metadata_reach_either_provider(self):
        sentinel = "SECRET_IMAGE_BYTES"
        self.rows[0].update(input_preview="data:image/png;base64," + sentinel,
                            image_path="C:/private/paper.png", raw={"image": sentinel})
        self.add_candidate(self.rows[0]["text"].replace("lịch", "dịch"))
        self.rows[0]["visual_candidates"][0]["image_url"] = sentinel
        context = {"id": "train-context-1", "text": "tình trạng quan liêu tại địa phương",
                   "cosine_similarity": 0.8, "image": sentinel}
        for provider in ("anthropic", "openai", "mistral"):
            with self.subTest(provider=provider), patch.dict(os.environ, {"OCR_LLM_PROVIDER": provider}), \
                 patch("llm_correction.retrieve_context", return_value=([context], {"status": "used"})):
                result, post = self.run_with_response(self.reply())
                payload = post.call_args.kwargs["json"]
                serialized = json.dumps(payload)
                self.assertEqual(result["status"], "unchanged")
                for forbidden in (sentinel, "paper.png", "data:image", '"image_url"',
                                  '"tools"', '"attachments"', '"file_id"'):
                    self.assertNotIn(forbidden, serialized)
                for message in payload["messages"]:
                    if isinstance(message["content"], list):
                        self.assertTrue(all(block["type"] == "text" for block in message["content"]))
                self.assertTrue(self.sent_data(post)["lines"][0]["retrieved_contexts"][0]["reference_only"])
                self.assertNotIn("image_verification", result)

    def test_disabled_missing_config_and_empty_input_make_no_network_call(self):
        with patch("llm_correction.httpx.Client") as client:
            self.assertEqual(correct_ocr(self.rows, False)["status"], "disabled")
            with patch.dict(os.environ, {"OCR_LLM_API_KEY": ""}):
                self.assertEqual(correct_ocr(self.rows, True)["status"], "unconfigured")
            self.assertEqual(correct_ocr([], True)["status"], "skipped")
            self.assertEqual(correct_ocr([{"text": "a" * 4001}], True)["status"], "skipped")
            client.assert_not_called()
        self.assertEqual(llm_status()["input_mode"], "text_only")
        self.assertFalse(llm_status()["images_sent"])

    def test_api_failures_preserve_ocr_and_hide_provider_details(self):
        for status in (401, 402, 429, 500, 307):
            with self.subTest(status=status):
                result, _ = self.run_with_response({"error": "SECRET_PROVIDER_DETAILS"}, status)
                self.assertEqual(result["status"], "error")
                self.assertIsNone(result["text"])
                self.assertNotIn("SECRET", result["message"])
                if status == 402:
                    self.assertIn("ngân sách API", result["message"])
        for exc in (httpx.ReadTimeout("secret URL"), httpx.ConnectError("secret URL")):
            result, _ = self.run_with_response({}, error=exc)
            self.assertEqual(result["status"], "error")
            self.assertNotIn("secret", result["message"])

    def test_malformed_truncated_or_invalid_uncertainty_is_rejected(self):
        invalid = ({}, {"content": []}, self.reply(uncertain=["không tồn tại"]),
                   {"stop_reason": "max_tokens", "content": self.reply()["content"]},
                   {"stop_reason": "end_turn", "content": [{"type": "text", "text": "không rõ"}]})
        for data in invalid:
            with self.subTest(data=data):
                result, _ = self.run_with_response(data)
                self.assertEqual(result["status"], "error")
                self.assertIsNone(result["text"])

    def test_uncertainty_and_unchanged_text_are_explicit(self):
        result, _ = self.run_with_response(self.reply(uncertain=["lịch"]))
        self.assertEqual(result["status"], "unchanged")
        self.assertEqual(result["uncertain_spans"], ["lịch"])
        self.assertEqual(result["changes"], [])

    def test_openai_text_request_and_incomplete_reply(self):
        with patch.dict(os.environ, {"OCR_LLM_PROVIDER": "openai", "OCR_LLM_BASE_URL": "https://test.invalid/v1"}):
            result, post = self.run_with_response(self.reply())
            self.assertEqual(result["status"], "unchanged")
            self.assertEqual(post.call_args.args[0], "https://test.invalid/v1/chat/completions")
            self.assertIsInstance(post.call_args.kwargs["json"]["messages"][1]["content"], str)
            data = self.reply()
            data["choices"][0]["finish_reason"] = "length"
            result, _ = self.run_with_response(data)
            self.assertEqual(result["status"], "error")

    def test_mistral_native_request_selects_ocr_candidate_in_json_mode(self):
        with patch.dict(os.environ, {"OCR_LLM_PROVIDER": "mistral",
                                    "OCR_LLM_BASE_URL": "https://api.mistral.ai/v1"}):
            corrected = self.rows[0]["text"].replace("lịch", "dịch")
            self.add_candidate(corrected)
            result, post = self.run_with_response(self.reply([
                {"line_id": "line-1", "candidate_id": "line-1-c1"}]))
            self.assertEqual(result["text"], corrected)
            self.assertEqual(post.call_args.args[0], "https://api.mistral.ai/v1/chat/completions")
            self.assertEqual(post.call_args.kwargs["headers"]["Authorization"], "Bearer test-key")
            payload = post.call_args.kwargs["json"]
            self.assertEqual(payload["max_tokens"], 2400)
            self.assertNotIn("max_completion_tokens", payload)
            self.assertEqual(payload["response_format"], {"type": "json_object"})
            self.assertEqual(payload["temperature"], 0)
            data = self.reply()
            data["choices"][0]["finish_reason"] = "length"
            self.assertEqual(self.run_with_response(data)[0]["status"], "error")

    def test_mistral_environment_fallback_and_project_overrides(self):
        with patch.dict(os.environ, {"OCR_LLM_PROVIDER": "mistral", "MISTRAL_API_KEY": "native-key",
                                    "MISTRAL_MODEL": "mistral-small-latest"}, clear=True):
            config = LLMConfig.from_env()
            self.assertEqual(config.base_url, "https://api.mistral.ai/v1")
            self.assertEqual(config.model, "mistral-small-latest")
            self.assertEqual(config.api_key, "native-key")
            self.assertNotIn("native-key", repr(config))
            with patch.dict(os.environ, {"OCR_LLM_API_KEY": "override-key", "OCR_LLM_MODEL": "custom-chat"}):
                config = LLMConfig.from_env()
                self.assertEqual(config.api_key, "override-key")
                self.assertEqual(config.model, "custom-chat")
                self.assertNotIn("override-key", json.dumps(llm_status()))

    def test_anthropic_gateway_uses_auth_token_custom_header_and_timeout_ms(self):
        with patch.dict(os.environ, {
            "ANTHROPIC_AUTH_TOKEN": "gateway-token", "ANTHROPIC_BASE_URL": "https://test.invalid/v1/ai",
            "ANTHROPIC_MODEL": "claude-sonnet-4-6", "API_TIMEOUT_MS": "3000000",
            "ANTHROPIC_CUSTOM_HEADERS": "X-ZUNEF-CLIENT: claude-code",
        }, clear=True):
            config = LLMConfig.from_env()
            self.assertEqual(config.provider, "anthropic")
            self.assertEqual(config.timeout, 3000)
            self.assertEqual(config.model, "claude-sonnet-4-6")
            result, post = self.run_with_response(self.reply())
            self.assertEqual(result["status"], "unchanged")
            self.assertEqual(post.call_args.args[0], "https://test.invalid/v1/ai/v1/messages")
            headers = post.call_args.kwargs["headers"]
            self.assertEqual(headers["Authorization"], "Bearer gateway-token")
            self.assertEqual(headers["X-ZUNEF-CLIENT"], "claude-code")
            self.assertNotIn("x-api-key", headers)
            with patch.dict(os.environ, {"OCR_LLM_TIMEOUT": "20"}):
                self.assertEqual(LLMConfig.from_env().timeout, 20)
            for invalid in ("nan", "inf", "0", "-1", "3600001"):
                with self.subTest(timeout_ms=invalid), patch.dict(os.environ, {"API_TIMEOUT_MS": invalid}):
                    self.assertFalse(llm_status()["configured"])

    def test_free_text_synonym_rewrite_is_rejected_without_another_call(self):
        self.rows = [{"text": "khắc phục tình trạng ô nhiễm tại địa phương"}]
        for proposed in ("giải quyết tình trạng ô nhiễm tại địa phương", self.rows[0]["text"]):
            result, _ = self.run_with_response(self.reply(obj={"text": proposed, "uncertain_spans": []}))
            self.assertEqual(result["status"], "rejected")
            self.assertIsNone(result["text"])

    def test_ngram_scores_reach_the_text_selector_without_creating_candidates(self):
        self.add_candidate(self.rows[0]["text"].replace("lịch", "dịch"))
        def annotate(items):
            return [{**item, "ngram_mean_log_probability": -2.5, "ngram_oov_ratio": 0}
                    for item in items], {"status": "used"}
        with patch("llm_correction.annotate_candidates", side_effect=annotate):
            result, post = self.run_with_response(self.reply())
        candidates = self.sent_data(post)["lines"][0]["candidates"]
        self.assertEqual(len(candidates), 2)
        self.assertTrue(all(item['ngram_mean_log_probability'] == -2.5 for item in candidates))
        self.assertEqual(result['ngram_candidate_count'], 2)

    def test_changed_numbers_require_an_actual_ocr_candidate(self):
        self.rows = [{"text": "kết quả thực hiện trong năm 2024"}]
        selection = [{"line_id": "line-1", "candidate_id": "line-1-c1"}]
        result, _ = self.run_with_response(self.reply(selection))
        self.assertEqual(result["status"], "rejected")
        candidate = "kết quả thực hiện trong năm 2025"
        self.add_candidate(candidate)
        result, _ = self.run_with_response(self.reply(selection))
        self.assertEqual(result["status"], "applied")
        self.assertEqual(result["text"], candidate)

    def test_missing_duplicate_foreign_or_cross_line_choices_are_rejected(self):
        self.rows = [{"text": "dòng thứ nhất"}, {"text": "dòng thứ hai"}]
        cases = [[], [{"line_id": "line-1", "candidate_id": "line-1-c0"}],
                 [{"line_id": "line-1", "candidate_id": "line-1-c0"}] * 2,
                 [{"line_id": "line-1", "candidate_id": "line-2-c0"},
                  {"line_id": "line-2", "candidate_id": "line-1-c0"}],
                 [{"line_id": "line-1", "candidate_id": "line-1-c0"},
                  {"line_id": "unknown", "candidate_id": "line-2-c0"}]]
        for selection in cases:
            with self.subTest(selection=selection):
                result, _ = self.run_with_response(self.reply(selection))
                self.assertEqual(result["status"], "rejected")

    def test_multiple_lines_are_reconstructed_in_original_order(self):
        self.rows = [{"text": "dòng một bị lổi"}, {"text": "dòng hai giữ nguyên"}]
        self.add_candidate("dòng một bị lỗi")
        result, _ = self.run_with_response(self.reply([
            {"line_id": "line-2", "candidate_id": "line-2-c0"},
            {"line_id": "line-1", "candidate_id": "line-1-c1"}]))
        self.assertEqual(result["status"], "applied")
        self.assertEqual(result["text"], "dòng một bị lỗi\ndòng hai giữ nguyên")

    def test_large_local_error_uses_ctc_text_and_never_an_image_reread(self):
        self.rows = [{"text": "Tuy không nối chuyện được với Nu rất nhiều lần gọi"}]
        corrected = "Tuy không nói chuyện được với PV sau rất nhiều lần gọi"
        self.add_candidate(corrected)
        result, _ = self.run_with_response(self.reply([
            {"line_id": "line-1", "candidate_id": "line-1-c1"}]))
        self.assertEqual(result["status"], "applied")
        self.assertEqual(result["text"], corrected)
        self.assertNotIn("image_verification", result)

    def test_candidates_are_deduplicated_and_nonfinite_scores_stay_local(self):
        self.rows[0]["visual_candidates"] = [
            {"text": self.rows[0]["text"], "ctc_log_probability": -3.0}, {"text": "câu hoàn toàn khác"},
            {"text": self.rows[0]["text"].replace("lịch", "dịch"), "ctc_log_probability": float("nan")},
            {"text": 123}, {"text": ""}]
        result, post = self.run_with_response(self.reply())
        self.assertEqual(result["visual_candidate_count"], 1)
        self.assertEqual(len(self.sent_data(post)["lines"][0]["candidates"]), 2)
        self.assertEqual(self.sent_data(post)["lines"][0]["candidates"][0]["ctc_log_probability"], -3.0)
        self.assertNotIn("NaN", json.dumps(post.call_args.kwargs["json"]))


if __name__ == "__main__":
    unittest.main()
