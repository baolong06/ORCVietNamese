import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from PIL import Image
import inference
import ocr_comparison as comparison
import server


class ComparisonTests(unittest.TestCase):
    def bundle(self, root):
        run=root/'crnn_lstm_v1'
        run.mkdir()
        self.write(root/'protocol.json',{'smoke':False,'manifest_sha256':{'train.tsv':'train'},'test_manifest_sha256':'test'})
        self.write(run/'provenance.json',{'model_type':'crnn_lstm_v1','arguments':{'smoke':False},'manifest_sha256':{'train.tsv':'train'}})
        self.write(run/'result.json',{'status':'completed','llm':False,'language_model':False,'batch_single_mismatches':0,
            'official_test_evaluated':True,'official_test_provenance':{'manifest_sha256':'test','checkpoint_sha256':'weights'}})
        self.write(run/'deployment.json',{'selected_epoch':21,'checkpoint_sha256':'weights'})
        (run/'best.pdparams').write_bytes(b'checkpoint')
        return run

    def write(self,path,data):
        path.write_text(json.dumps(data),encoding='utf-8')

    def test_completed_bundle_requires_full_run_split_and_checkpoint_identity(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            run=self.bundle(root)
            with patch('ocr_comparison.suite_root',return_value=root):
                bundle=comparison.approved_bundle('crnn_lstm_v1')
                self.assertTrue(bundle['visual_only'])
                self.assertEqual(bundle['checkpoint_sha256'],'weights')
                for path,key,value in ((root/'protocol.json','smoke',True),
                    (run/'result.json','llm',True),(run/'result.json','batch_single_mismatches',1)):
                    original=json.loads(path.read_text())
                    self.write(path,{**original,key:value})
                    self.assertIsNone(comparison.approved_bundle('crnn_lstm_v1'))
                    self.write(path,original)
                self.write(run/'deployment.json',{'selected_epoch':21,'checkpoint_sha256':'wrong'})
                self.assertIsNone(comparison.approved_bundle('crnn_lstm_v1'))

    def test_training_progress_has_no_fake_scores_or_private_paths(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            run=root/'crnn_lstm_v1'
            run.mkdir()
            self.write(run/'status.json',{'status':'training','stage':'word','epoch':1,'step':100,'steps':5226})
            self.write(run/'best_metrics.json',{'validation':{'cer':0.9}})
            with patch('ocr_comparison.suite_root',return_value=root):
                result=comparison.comparison_status()
            self.assertEqual(len(result['models']),5)
            row=result['models'][1]
            self.assertFalse(row['ready'])
            self.assertIsNone(row['validation'])
            self.assertIsNone(row['test'])
            self.assertNotIn(str(root),json.dumps(result))

    def test_baseline_cannot_enable_llm_even_if_client_requests_it(self):
        label='CNN–BiLSTM–CTC'
        bundle={'type':'crnn_lstm_v1','algo':label,'visual_only':True}
        with patch.dict(inference.MODEL_MAP,{label:bundle}), patch('server.refresh_model_map'), \
             patch('server.run_inference',return_value=([{'text':'chữ Việt','conf':None}],0.1,'')), \
             patch('server.correct_ocr',return_value={'status':'disabled'}) as correct:
            response=server.infer(Image.new('RGB',(128,64),'white'),label,False,True)
        self.assertTrue(response['ok'])
        self.assertFalse(correct.call_args.args[1])

    def test_full_corpus_suite_has_six_new_models_without_legacy_metrics(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            self.write(root/'protocol.json',{'version':2,'smoke':False,'dataset_summary':{'split_counts':{
                'train':{'word':83614,'line':5475,'paragraph':860},
                'val':{'word':9111,'line':574,'paragraph':93},
                'test':{'word':18020,'line':1224,'paragraph':191}}}})
            with patch('ocr_comparison.suite_root',return_value=root):
                result=comparison.comparison_status()
            self.assertEqual(len(result['models']),6)
            self.assertEqual(result['models'][0]['model_type'],'crnn_lstm_v1')
            self.assertIn('htr_convtext_v1',[row['model_type'] for row in result['models']])
            self.assertTrue(result['full_corpus'])
            self.assertEqual(result['dataset_counts']['train']['paragraph'],860)
            self.assertTrue(all(not r['ready'] and r['validation'] is None for r in result['models']))

    def test_full_suite_failure_overrides_stale_training_status(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);(root/'context_htr_v1').mkdir()
            self.write(root/'protocol.json',{'version':2})
            self.write(root/'suite_status.json',{'status':'failed','model_type':'context_htr_v1'})
            self.write(root/'context_htr_v1/status.json',{'status':'training','stage':'joint','epoch':2})
            with patch('ocr_comparison.suite_root',return_value=root):
                result=comparison.comparison_status()
            row=next(row for row in result['models'] if row['model_type']=='context_htr_v1')
            self.assertEqual(row['status'],'failed')
            self.assertFalse(row['ready'])

    def test_convtext_uses_verified_full_corpus_bundle_without_llm_at_inference(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);run=root/'htr_convtext_v1';run.mkdir()
            summary={'split_counts':{'test':{'word':18020,'line':1224,'paragraph':191}}}
            hashes={'word_test.jsonl':'word','line_test.jsonl':'line','paragraph_test.jsonl':'paragraph'}
            self.write(root/'protocol.json',{'version':2,'smoke':False,'dataset_summary':summary,'manifest_sha256':hashes})
            self.write(run/'provenance.json',{'model_type':'htr_convtext_v1','arguments':{'smoke':False},'data_summary':summary})
            result={'full_corpus':True,'status':'completed','llm':False,'language_model':False,
                    'batch_single_mismatches':0,'official_test_evaluated':True,'llm_context_distillation':True,
                    'test_provenance':{'manifests_sha256':hashes,'checkpoint_sha256':'weights'}}
            self.write(run/'result.json',result)
            self.write(run/'deployment.json',{'selected_epoch':52,'checkpoint_sha256':'weights'})
            (run/'best.pdparams').write_bytes(b'checkpoint')
            with patch('ocr_comparison.suite_root',return_value=root):
                bundle=comparison.approved_bundle('htr_convtext_v1')
                self.assertTrue(bundle['llm_context_distillation'])
                self.assertFalse(bundle['supports_llm'])
                self.assertEqual(bundle['input_pipeline'],'paragraph_row_ctc_v1')
                self.write(run/'result.json',{**result,'test_provenance':{'manifests_sha256':{'wrong':'split'},'checkpoint_sha256':'weights'}})
                self.assertIsNone(comparison.approved_bundle('htr_convtext_v1'))

    def test_full_models_replace_old_checkpoint_instead_of_mixing_versions(self):
        saved=dict(inference.MODEL_MAP)
        bundle={'algo':'CNN–BiLSTM–CTC','visual_only':True,'type':'crnn_lstm_v1'}
        try:
            with patch('inference.available_models',return_value={'CNN–BiLSTM–CTC':bundle}):
                inference.refresh_model_map()
                self.assertEqual(inference.MODEL_MAP,{'CNN–BiLSTM–CTC':bundle})
        finally:
            inference.MODEL_MAP.clear();inference.MODEL_MAP.update(saved)

    def test_old_line_checkpoint_cannot_silently_accept_paragraph_images(self):
        with patch('server.refresh_model_map'):
            response=server.infer(Image.new('RGB',(128,64),'white'),'HTR cải tiến',False,False,'paragraph')
        self.assertFalse(response['ok'])
        self.assertIn('paragraph',response['error'])


if __name__=='__main__':
    unittest.main()
