import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

from train_htr import paddle,nn,np
from convtext_htr import HTRConvText
from convtext_targets import auxiliary_loss,document_from_path,load_targets


class ConvTextTests(unittest.TestCase):
    def test_teacher_targets_change_auxiliary_loss_not_recognition_inputs(self):
        paddle.seed(903)
        model=HTRConvText(7)
        image=paddle.randn([2,1,80,64]);lengths=paddle.to_tensor([16,16],dtype='int64')
        model.train()
        logits=model(image,lengths)
        targets={'train_data/1':np.ones(384,dtype='float32')/np.sqrt(384)}
        aux=auxiliary_loss(model.context_predictions,['x/train_data/1/1.jpg','x/train_data/1/2.jpg'],targets)
        ctc=nn.CTCLoss(blank=0)(logits.transpose([1,0,2]),paddle.to_tensor([[1,2],[3,4]],dtype='int32'),
            lengths.cpu(),paddle.to_tensor([2,2],dtype='int64'))
        (ctc+.05*aux).backward()
        for name,p in model.named_parameters():
            self.assertIsNotNone(p.grad,name)
            self.assertTrue(bool(paddle.isfinite(p.grad).all()),name)
        model.eval();model.context_predictions=[]
        with paddle.no_grad():output=model(image,lengths)
        self.assertEqual(list(output.shape),[2,16,7])
        self.assertEqual(model.context_predictions,[])

    def test_heldout_paths_cannot_enter_auxiliary_loss(self):
        for path in ('root/test_data/250/1.jpg','root/val_data/2/1.jpg'):
            with self.assertRaisesRegex(ValueError,'train images'):document_from_path(path)

    def test_scheduler_uses_visual_models_when_teacher_is_missing(self):
        path=Path(__file__).with_name('kaggle')/'run_parallel.py'
        spec=importlib.util.spec_from_file_location('scheduler_test',path)
        module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
        pending=list(module.MODELS)
        first=module.next_model(pending,False);pending.remove(first)
        second=module.next_model(pending,False)
        self.assertEqual((first,second),('context_htr_v1','crnn_lstm_v1'))
        self.assertEqual(module.next_model(pending,True),'htr_convtext_v1')
        self.assertIsNone(module.next_model(['htr_convtext_v1'],False))

    def test_teacher_cache_must_match_train_source_and_vector_checksum(self):
        import hashlib
        with tempfile.TemporaryDirectory() as tmp:
            folder=Path(tmp)
            vectors=np.ones((1,384),dtype='float32')/np.sqrt(384)
            np.save(folder/'vectors.npy',vectors)
            metadata={'split':'train','documents':['train_data/1'],'train_paragraph_manifest_sha256':'source-train',
                      'vectors_sha256':hashlib.sha256((folder/'vectors.npy').read_bytes()).hexdigest()}
            (folder/'metadata.json').write_text(json.dumps(metadata))
            summary={'files_sha256':{'paragraph_train.jsonl':'portable-train'},
                     'source_files_sha256':{'paragraph_train.jsonl':'source-train'}}
            targets,_=load_targets(folder,summary)
            np.testing.assert_array_equal(targets['train_data/1'],vectors[0])
            metadata['split']='test';(folder/'metadata.json').write_text(json.dumps(metadata))
            with self.assertRaisesRegex(ValueError,'training partition'):load_targets(folder,summary)
            metadata['split']='train';(folder/'metadata.json').write_text(json.dumps(metadata))
            with (folder/'vectors.npy').open('ab') as stream:stream.write(b'bad')
            with self.assertRaisesRegex(ValueError,'checksum'):load_targets(folder,summary)


if __name__=='__main__':unittest.main()
