import tempfile
from pathlib import Path
import unittest

from train_htr import HTR, nn, np, paddle
from baseline_models import BASELINES, make_baseline
from context_htr import model_from_provenance


class BaselineTests(unittest.TestCase):
    def test_distinct_architectures_have_finite_ctc_gradients_and_updates(self):
        counts = []
        for name in BASELINES:
            with self.subTest(model=name):
                paddle.seed(6101)
                model = make_baseline(7, name)
                counts.append(sum(int(np.prod(p.shape)) for p in model.parameters()))
                image = paddle.randn([2, 1, 80, 64])
                lengths = paddle.to_tensor([16, 16], dtype='int64')
                logits = model(image, lengths)
                self.assertEqual(list(logits.shape), [2, 16, 7])
                loss = nn.CTCLoss(blank=0)(logits.transpose([1, 0, 2]),
                    paddle.to_tensor([[1, 2, 2], [2, 3, 4]], dtype='int32'), lengths.cpu(),
                    paddle.to_tensor([3, 3], dtype='int64'))
                self.assertTrue(bool(paddle.isfinite(loss).item()))
                loss.backward()
                for key, parameter in model.named_parameters():
                    self.assertIsNotNone(parameter.grad, key)
                    self.assertTrue(bool(paddle.isfinite(parameter.grad).all().item()), key)
                old = model.head.weight.numpy().copy()
                optimizer = paddle.optimizer.AdamW(learning_rate=0.001, parameters=model.parameters())
                optimizer.step()
                self.assertGreater(float(np.abs(model.head.weight.numpy()-old).sum()), 0)
        self.assertEqual(len(set(counts)), 4)

    def test_valid_logits_ignore_right_padding_and_batch_companions(self):
        for name in BASELINES:
            with self.subTest(model=name):
                paddle.seed(6102)
                model = make_baseline(7, name)
                model.eval()
                short = paddle.randn([1, 1, 80, 64])
                padded = paddle.concat([short, paddle.full([1, 1, 80, 64], -1.)], axis=-1)
                other = paddle.randn([1, 1, 80, 128])
                with paddle.no_grad():
                    alone = model(short, paddle.to_tensor([16], dtype='int64'))
                    batch = model(paddle.concat([padded, other]), paddle.to_tensor([16, 32], dtype='int64'))[:1, :16]
                np.testing.assert_allclose(alone.numpy(), batch.numpy(), atol=5e-5, rtol=5e-4)

    def test_checkpoint_roundtrip_uses_architecture_from_provenance(self):
        with tempfile.TemporaryDirectory() as tmp:
            for name in BASELINES:
                with self.subTest(model=name):
                    provenance = {'model_type':name, 'alphabet':['a', 'b', 'c']}
                    original = model_from_provenance(provenance)
                    path = Path(tmp)/f'{name}.pdparams'
                    paddle.save(original.state_dict(), str(path))
                    restored = model_from_provenance(provenance)
                    restored.set_state_dict(paddle.load(str(path)))
                    self.assertEqual(list(original.state_dict()), list(restored.state_dict()))
                    for key in original.state_dict():
                        np.testing.assert_array_equal(original.state_dict()[key].numpy(), restored.state_dict()[key].numpy())


if __name__ == '__main__':
    unittest.main()
