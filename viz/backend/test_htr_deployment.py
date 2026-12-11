import json
from pathlib import Path
from types import SimpleNamespace
import tempfile
import unittest
from unittest.mock import patch

import inference


class DeploymentTests(unittest.TestCase):
    def response(self, checkpoint=None, duplicate=False):
        data = {"text": "chữ viết tay", "conf": None,
                "checkpoint_sha256": checkpoint or inference.HTR_CHECKPOINT_SHA256,
                "input_preview": "data:image/png;base64,secret-image-bytes"}
        marker = "OCR_RESULT_JSON=" + json.dumps(data, ensure_ascii=False) + "\n"
        return SimpleNamespace(returncode=0, stdout="worker log\n" + marker * (2 if duplicate else 1), stderr="warning")

    def with_run(self, root):
        (root / "best.pdparams").write_bytes(b"weights")
        (root / "provenance.json").write_text("{}", encoding="utf-8")

    def test_new_model_routes_to_gpu_cli_with_pinned_checkpoint(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.with_run(root)
            with patch.object(inference, "HTR_RUN_DIR", tmp), \
                 patch.object(inference.subprocess, "run", return_value=self.response()) as runner:
                rows, elapsed, raw = inference.run_inference("uploaded.jpg", "HTR cải tiến")
            cmd = runner.call_args.args[0]
            self.assertIn("--expected-checkpoint-sha256", cmd)
            self.assertIn(inference.HTR_CHECKPOINT_SHA256, cmd)
            self.assertIn("--include-preview", cmd)
            self.assertIn("training", cmd[1])
            self.assertEqual(runner.call_args.kwargs["cwd"], str(inference.REPO_ROOT))
            self.assertEqual(rows[0]["text"], "chữ viết tay")
            self.assertIsNone(rows[0]["conf"])
            self.assertNotIn("secret-image-bytes", raw)
            self.assertGreaterEqual(elapsed, 0)

    def test_missing_bundle_fails_without_silent_legacy_fallback(self):
        with tempfile.TemporaryDirectory() as tmp:
            with patch.object(inference, "HTR_RUN_DIR", tmp), patch.object(inference.subprocess, "run") as runner:
                with self.assertRaisesRegex(RuntimeError, "HTR_RUN_DIR"):
                    inference.run_inference("uploaded.jpg", "HTR cải tiến")
                runner.assert_not_called()

    def test_forged_or_duplicated_results_are_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.with_run(Path(tmp))
            for result in (self.response(checkpoint="wrong-checkpoint"), self.response(duplicate=True)):
                with self.subTest(result=result):
                    with patch.object(inference, "HTR_RUN_DIR", tmp), \
                         patch.object(inference.subprocess, "run", return_value=result):
                        with self.assertRaises(RuntimeError):
                            inference.run_inference("uploaded.jpg", "HTR cải tiến")


if __name__ == "__main__":
    unittest.main()
