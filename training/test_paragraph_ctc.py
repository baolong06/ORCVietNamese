import tempfile
from pathlib import Path
import unittest

from train_htr import paddle,np,nn
from paragraph_ctc import paragraph_lines,paragraph_logits
from baseline_models import BASELINES,make_baseline
from context_htr import ContextHTR
from full_corpus_runtime import ParagraphCTC


class ParagraphTests(unittest.TestCase):
    def test_line_detection_uses_pixels_only_and_keeps_reading_order(self):
        image=np.full((240,1024),255,dtype='uint8')
        for top,width in ((20,800),(100,500),(180,300)):
            image[top:top+25,20:width]=0
        lines=paragraph_lines(image)
        self.assertEqual(len(lines),3)
        self.assertGreater(lines[0].shape[1],lines[1].shape[1])
        self.assertGreater(lines[1].shape[1],lines[2].shape[1])
        self.assertTrue(all(line.shape[0]==80 and line.shape[1]%4==0 for line in lines))
        with self.assertRaises(ValueError):paragraph_lines(np.full_like(image,255))

    def test_full_paragraph_ctc_backpropagates_through_every_line(self):
        class SmallRecognizer(nn.Layer):
            def __init__(self):super().__init__();self.projection=nn.Linear(1,5)
            def forward(self,image,lengths):
                values=image.mean(axis=2).transpose([0,2,1])[:,::4,:]
                return self.projection(values)
        model=SmallRecognizer()
        lines=[np.full((80,64),70,dtype='uint8'),np.full((80,96),180,dtype='uint8')]
        logits=paragraph_logits(model,lines,5,1)
        self.assertEqual(list(logits.shape),[1,16+3+24,5])
        logits.retain_grads()
        labels=paddle.to_tensor([[2,3,1,4,2]],dtype='int32')
        loss=nn.CTCLoss(blank=0)(logits.transpose([1,0,2]),labels,
            paddle.to_tensor([43],dtype='int64',place=paddle.CPUPlace()),paddle.to_tensor([5],dtype='int64'))
        loss.backward()
        self.assertTrue(bool(paddle.isfinite(loss).item()))
        self.assertGreater(float(paddle.abs(logits.grad[:,:16]).sum()),0)
        self.assertGreater(float(paddle.abs(logits.grad[:,19:]).sum()),0)
        self.assertGreater(float(paddle.abs(model.projection.weight.grad).sum()),0)

    def test_cpu_ctc_bridge_matches_native_loss_and_scaled_gradient(self):
        paddle.seed(73)
        scores=paddle.randn([18,1,5]);scores.stop_gradient=False
        copy=scores.clone().detach();copy.stop_gradient=False
        labels=np.array([[2,3,1,4]],dtype='int32')
        lengths=np.array([18],dtype='int64');targets=np.array([4],dtype='int64')
        native=(nn.CTCLoss(blank=0,reduction='none')(scores,paddle.to_tensor(labels),
            paddle.to_tensor(lengths,place=paddle.CPUPlace()),paddle.to_tensor(targets))/4).mean()
        bridged=ParagraphCTC.apply(copy,labels,lengths,targets)
        (native*3.7).backward();(bridged*3.7).backward()
        np.testing.assert_allclose(native.numpy(),bridged.numpy(),atol=1e-5,rtol=1e-5)
        np.testing.assert_allclose(scores.grad.numpy(),copy.grad.numpy(),atol=2e-5,rtol=2e-4)


if __name__=='__main__':unittest.main()
