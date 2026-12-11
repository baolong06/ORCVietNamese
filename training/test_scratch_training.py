import random
from pathlib import Path
import tempfile
import unittest

from train_context_scratch import epoch_lr, restore_optimizer, save_training_state, seed_epoch
from train_htr import nn, np, paddle


class ScratchTrainingTests(unittest.TestCase):
    def test_optimizer_resume_matches_next_uninterrupted_update(self):
        paddle.seed(43)
        model = nn.Linear(3, 2)
        optimizer = paddle.optimizer.AdamW(learning_rate=0.001, parameters=model.parameters())
        scaler = paddle.amp.GradScaler(enable=False)
        x = paddle.to_tensor([[1., 2., 3.], [2., 1., 0.]])
        def update(layer, opt):
            layer(x).square().mean().backward()
            opt.step()
            opt.clear_grad()
        update(model, optimizer)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "state.pdparams"
            progress = {"completed": [["word", 1]], "best_line_cer": 0.8}
            save_training_state(path, model, optimizer, scaler, progress)
            saved = paddle.load(str(path))
            resumed = nn.Linear(3, 2)
            resumed.set_state_dict(saved["model"])
            resumed_opt = paddle.optimizer.AdamW(learning_rate=0.001, parameters=resumed.parameters())
            restore_optimizer(resumed, resumed_opt, saved)
            update(model, optimizer)
            update(resumed, resumed_opt)
            for a, b in zip(model.parameters(), resumed.parameters()):
                np.testing.assert_allclose(a.numpy(), b.numpy(), atol=1e-7, rtol=1e-6)
            self.assertEqual(saved["progress"], progress)
            self.assertFalse(path.with_name(path.name + ".pending").exists())

    def test_epoch_restart_has_reproducible_rng(self):
        seed_epoch(83, "line", 2)
        first = (random.random(), float(np.random.rand()), paddle.rand([3]).numpy())
        seed_epoch(83, "line", 2)
        second = (random.random(), float(np.random.rand()), paddle.rand([3]).numpy())
        self.assertEqual(first[:2], second[:2])
        np.testing.assert_array_equal(first[2], second[2])

    def test_lr_warms_up_then_decays(self):
        self.assertAlmostEqual(epoch_lr(0.0002, 1, 60, 2), 0.0001)
        self.assertAlmostEqual(epoch_lr(0.0002, 2, 60, 2), 0.0002)
        self.assertAlmostEqual(epoch_lr(0.0002, 60, 60, 2), 0.00002)
        self.assertGreater(epoch_lr(0.0002, 30, 60, 2), epoch_lr(0.0002, 50, 60, 2))


if __name__ == "__main__":
    unittest.main()
