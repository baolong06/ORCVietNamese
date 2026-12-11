import hashlib
import json
from pathlib import Path
import tempfile
import unittest
import subprocess
import zipfile
from unittest.mock import Mock,patch

import manage_runs
from run_parallel import verify_checkpoint


class ContinuationTests(unittest.TestCase):
    def test_dns_failure_retries_submission_after_confirming_no_remote_run(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            responses=[(1,'NameResolutionError: getaddrinfo failed'),
                       (0,'KernelWorkerStatus.COMPLETE'),(0,'Kernel version 26 successfully pushed')]
            with patch.object(manage_runs,'command',side_effect=responses) as command, \
                    patch.object(manage_runs.time,'sleep') as sleep:
                result=manage_runs.submit_continuation(root/'metadata.json',root/'status.json',root/'push.txt')
            self.assertIn('successfully pushed',result)
            self.assertEqual(command.call_count,3)
            sleep.assert_called_once_with(60)

    def test_lost_push_response_recovers_existing_run_without_duplicate_push(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            with patch.object(manage_runs,'command',side_effect=[(124,'timeout'),(0,'KernelWorkerStatus.QUEUED')]) as command, \
                    patch.object(manage_runs.time,'sleep') as sleep:
                result=manage_runs.submit_continuation(root/'metadata.json',root/'status.json',root/'push.txt')
            self.assertIn('QUEUED',result)
            self.assertEqual(command.call_count,2)
            sleep.assert_not_called()

    def test_invalid_submission_records_repair_state_instead_of_retrying(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            with patch.object(manage_runs,'command',return_value=(1,'Invalid dataset source')), \
                    patch.object(manage_runs.time,'sleep') as sleep:
                with self.assertRaises(RuntimeError):
                    manage_runs.submit_continuation(root/'metadata.json',root/'status.json',root/'push.txt')
            self.assertEqual(json.loads((root/'status.json').read_text())['status'],'needs_repair')
            sleep.assert_not_called()

    def test_timed_out_cli_stops_upload_child_and_returns_retryable_status(self):
        process=Mock(pid=123)
        process.communicate.side_effect=[subprocess.TimeoutExpired('kaggle',1),('partial output','')]
        child=Mock()
        with patch.object(manage_runs.subprocess,'Popen',return_value=process), \
                patch.object(manage_runs.psutil,'Process') as parent:
            parent.return_value.children.return_value=[child]
            code,message=manage_runs.command(['datasets','version'],timeout=1)
        self.assertEqual(code,124)
        self.assertIn('partial output',message)
        self.assertIn('timed out',message)
        child.kill.assert_called_once()
        process.kill.assert_called_once()

    def test_old_ready_version_is_not_mistaken_for_completed_upload(self):
        snapshots=[{'status':'ready','current_version_number':4},
                   {'status':'pending','current_version_number':5},
                   {'status':'ready','current_version_number':5}]
        with patch.object(manage_runs,'dataset_snapshot',side_effect=snapshots), \
                patch.object(manage_runs.time,'sleep') as sleep:
            version=manage_runs.wait_dataset_ready('owner/state',attempts=3,minimum_version=5)
        self.assertEqual(version,5)
        self.assertEqual(sleep.call_count,2)

    def test_continuation_pins_state_and_assets_without_changing_image_source(self):
        spec={'dataset_sources':['owner/images/2','bolong0916/ocr-six-training-state/8',
                                 'bolong0916/ocr-six-training-assets']}
        result=manage_runs.continuation_spec(spec,9,19)
        self.assertEqual(result['dataset_sources'],['owner/images/2',
            'bolong0916/ocr-six-training-state/9','bolong0916/ocr-six-training-assets/19'])
        self.assertEqual(spec['dataset_sources'][1],'bolong0916/ocr-six-training-state/8')

    def test_wrong_or_missing_mounted_checkpoint_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            checkpoint=Path(tmp)/'state.zip.bin'
            expected=hashlib.sha256(b'new checkpoint').hexdigest()
            with self.assertRaisesRegex(ValueError,'missing'):
                verify_checkpoint(checkpoint,expected)
            checkpoint.write_bytes(b'old checkpoint')
            with self.assertRaisesRegex(ValueError,'different checkpoint'):
                verify_checkpoint(checkpoint,expected)
            checkpoint.write_bytes(b'new checkpoint')
            verify_checkpoint(checkpoint,expected)

    def test_transport_compression_preserves_all_payloads(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);original=root/'state.zip';packed=root/'state.zip.bin'
            payloads={'model/latest_state.pdparams':b'weights and optimizer'*1000,
                      'model/history.json':b'[{"epoch":60}]'*1000,
                      '_frozen_source/trainer.py':b'print("trainer")'}
            with zipfile.ZipFile(original,'w') as z:
                for name,data in payloads.items():z.writestr(name,data)
            manage_runs.package_checkpoint(original,packed)
            with zipfile.ZipFile(packed) as z:
                self.assertEqual({name:z.read(name) for name in z.namelist()},payloads)
            self.assertLess(packed.stat().st_size,original.stat().st_size)

    def test_upload_retries_timeout_and_waits_for_new_version(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);(root/'state.zip.bin').write_bytes(b'checkpoint')
            with patch.object(manage_runs,'command',side_effect=[(124,'timeout'),(0,'accepted')]) as cmd, \
                    patch.object(manage_runs,'dataset_snapshot',return_value={'status':'ready','current_version_number':20}), \
                    patch.object(manage_runs,'wait_dataset_ready',return_value=21) as ready, \
                    patch.object(manage_runs.time,'sleep'):
                version=manage_runs.upload_checkpoint(['datasets','version'],root,21,root/'status.json')
            self.assertEqual(version,21)
            self.assertEqual(cmd.call_count,2)
            ready.assert_called_once_with('bolong0916/ocr-six-training-state',minimum_version=21)

    def test_upload_timeout_after_acceptance_does_not_reupload(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);(root/'state.zip.bin').write_bytes(b'checkpoint')
            with patch.object(manage_runs,'command',return_value=(124,'timeout')) as cmd, \
                    patch.object(manage_runs,'dataset_snapshot',return_value={'status':'pending','current_version_number':21}), \
                    patch.object(manage_runs,'wait_dataset_ready',return_value=21):
                self.assertEqual(manage_runs.upload_checkpoint(['datasets','version'],root,21,root/'status.json'),21)
            self.assertEqual(cmd.call_count,1)


if __name__=='__main__':unittest.main()
