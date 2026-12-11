import tempfile
from pathlib import Path
import unittest
from unittest.mock import patch

import cv2
import numpy as np
import paddle

from train_htr import HTR, Images, batches, cool, greedy, safe_gray


class HTRDataTests(unittest.TestCase):
    def test_masked_model_is_invariant_to_right_padding_and_batch_companions(self):
        paddle.seed(71)
        model = HTR(5, padding_mode="masked")
        model.eval()
        short = paddle.randn([1, 1, 80, 64])
        other = paddle.randn([1, 1, 80, 128])
        padded = paddle.concat([short, paddle.full([1, 1, 80, 64], -1.)], axis=-1)
        with paddle.no_grad():
            original = model(short, paddle.to_tensor([16], dtype="int64"))
            alone_padded = model(padded, paddle.to_tensor([16], dtype="int64"))[:, :16]
            together = model(paddle.concat([padded, other]), paddle.to_tensor([16,32], dtype="int64"))[0:1, :16]
        np.testing.assert_allclose(original.numpy(), alone_padded.numpy(), atol=2e-5, rtol=2e-4)
        np.testing.assert_allclose(original.numpy(), together.numpy(), atol=2e-5, rtol=2e-4)

    def test_batch_order_uses_image_geometry_and_is_independent_of_labels(self):
        class Data:
            def __init__(self, labels):
                self.rows = [(str(i), text) for i, text in enumerate(labels)]
            def get(self, i):
                return np.zeros((80, [128, 64, 96][i]), dtype=np.uint8)
        self.assertEqual(batches(Data(["a", "bbbb", "cc"]), 2, False),
                         batches(Data(["long text", "x", "other"]), 2, False))

    def test_thermal_pause_waits_for_the_lower_resume_threshold(self):
        with patch("train_htr.temperature", side_effect=[84, 83, 80]), \
             patch("train_htr.time.sleep") as pause:
            self.assertEqual(cool(84), 80)
            self.assertEqual(pause.call_count, 2)

    def test_ctc_greedy_collapses_repeats_but_keeps_repeats_separated_by_blank(self):
        ids = [1, 1, 0, 1, 2, 2, 0]
        scores = np.full((1, len(ids), 3), -10, dtype=np.float32)
        for i, value in enumerate(ids):
            scores[0, i, value] = 10
        decoded = greedy(paddle.to_tensor(scores), paddle.to_tensor([len(ids)]), ["a", "b"])
        self.assertEqual(decoded, ["aab"])

    def test_padding_is_white_and_ctc_length_supports_repeated_letters(self):
        with tempfile.TemporaryDirectory() as tmp:
            paths = []
            for name, width in [("short", 48), ("long", 120)]:
                p = Path(tmp) / f"{name}.png"
                cv2.imwrite(str(p), np.full((48, width), 255, np.uint8))
                paths.append(str(p))
            dataset = Images([(paths[0], "aaaaaa"), (paths[1], "b")], {"a": 1, "b": 2}, 256)
            images, labels, lengths, target_lengths = dataset.batch([0, 1], False)
            self.assertGreaterEqual(int(lengths[0]), 11)
            self.assertEqual(target_lengths.numpy().tolist(), [6, 1])
            self.assertTrue(np.all(images.numpy()[0, :, :, int(lengths[0])*4:] == -1))
            self.assertEqual(labels.numpy()[0, :6].tolist(), [1]*6)

    def test_dark_stroke_remains_filled(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "thick.png"
            pixels = np.full((64, 128), 255, np.uint8)
            pixels[15:49, 20:100] = 0
            cv2.imwrite(str(path), pixels)
            processed = safe_gray(str(path))
            self.assertEqual(int((processed == 0).sum()), 34 * 80)

    def test_input_geometry_does_not_reveal_target_length(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "same.png"
            cv2.imwrite(str(path), np.full((80, 128), 255, np.uint8))
            short = Images([(str(path), "a")], {"a": 1}, 1536)
            long = Images([(str(path), "aaaaaaaa")], {"a": 1}, 1536)
            self.assertTrue(np.array_equal(short.get(0), long.get(0)))

    def test_ctc_infeasible_geometry_is_rejected_without_target_based_stretch(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "narrow.png"
            cv2.imwrite(str(path), np.full((80, 16), 255, np.uint8))
            dataset = Images([(str(path), "aaaaaaaa")], {"a": 1}, 1536)
            with self.assertRaisesRegex(ValueError, "infeasible"):
                dataset.get(0)


if __name__ == "__main__":
    unittest.main()
