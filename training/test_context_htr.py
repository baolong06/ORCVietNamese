import unittest

from context_htr import ContextHTR
from train_htr import HTR, nn, np, paddle


class ContextTests(unittest.TestCase):
    def test_identity_initialization_preserves_trained_base(self):
        paddle.seed(913)
        base = HTR(7, "masked")
        candidate = ContextHTR(7)
        candidate.load_base(base.state_dict())
        base.eval()
        candidate.eval()
        image = paddle.randn([2, 1, 80, 96])
        lengths = paddle.to_tensor([16, 24], dtype="int64")
        with paddle.no_grad():
            before = base(image, lengths)
            after = candidate(image, lengths)
        np.testing.assert_allclose(before.numpy(), after.numpy(), atol=2e-5, rtol=2e-4)

    def test_learned_context_respects_padding(self):
        paddle.seed(914)
        model = ContextHTR(7)
        # Activate the new branches: test masking after they actually learn.
        for layer in model.visual_residual:
            nn.initializer.Normal(std=0.005)(layer.conv2.weight)
        for layer in model.attention:
            nn.initializer.Normal(std=0.005)(layer.projection.weight)
            nn.initializer.Normal(std=0.005)(layer.ff2.weight)
        model.eval()
        short = paddle.randn([1, 1, 80, 64])
        padded = paddle.concat([short, paddle.full([1, 1, 80, 64], -1.)], axis=-1)
        other = paddle.randn([1, 1, 80, 128])
        with paddle.no_grad():
            a = model(short, paddle.to_tensor([16], dtype="int64"))
            b = model(paddle.concat([padded, other]), paddle.to_tensor([16, 32], dtype="int64"))[0:1, :16]
        np.testing.assert_allclose(a.numpy(), b.numpy(), atol=3e-5, rtol=3e-4)

    def test_new_branches_receive_finite_learning_signal(self):
        model = ContextHTR(5)
        logits = model(paddle.randn([2, 1, 80, 64]), paddle.to_tensor([16, 16], dtype="int64"))
        loss = nn.CTCLoss(blank=0)(logits.transpose([1, 0, 2]),
            paddle.to_tensor([[1, 2], [2, 3]], dtype="int32"),
            paddle.to_tensor([16, 16], dtype="int64", place=paddle.CPUPlace()),
            paddle.to_tensor([2, 2], dtype="int64"))
        loss.backward()
        for param in [model.visual_residual[0].conv2.weight, model.attention[0].projection.weight]:
            self.assertTrue(bool(paddle.isfinite(param.grad).all().item()))
            self.assertGreater(float(paddle.abs(param.grad).sum().item()), 0)


if __name__ == "__main__":
    unittest.main()
