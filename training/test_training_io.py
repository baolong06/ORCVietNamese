import contextlib
import ctypes
import io
import json
import os
from pathlib import Path
import tempfile
import threading
import unittest
from unittest.mock import patch

from training_io import atomic_json,publish_status,replace_file


class TrainingIOTests(unittest.TestCase):
    def test_transient_reader_lock_retries_and_publishes_complete_json(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'state.json';path.write_text('{"epoch": 1}')
            replace=os.replace
            failures=[PermissionError('reader lock'),PermissionError('reader lock')]
            def retry(source,target):
                if failures:raise failures.pop()
                return replace(source,target)
            with patch('training_io.os.replace',side_effect=retry) as calls,patch('training_io.time.sleep') as pause:
                atomic_json(path,{'epoch':2,'text':'chữ Việt'})
            self.assertEqual(calls.call_count,3)
            self.assertEqual(pause.call_count,2)
            self.assertEqual(json.loads(path.read_text(encoding='utf-8')),{'epoch':2,'text':'chữ Việt'})
            self.assertEqual(list(Path(tmp).glob('*.pending')),[])

    def test_permanent_status_failure_does_not_raise_or_destroy_previous_state(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'status.json';path.write_text('{"epoch":1}')
            with patch('training_io.os.replace',side_effect=PermissionError('locked')), \
                 patch('training_io.time.sleep'),contextlib.redirect_stderr(io.StringIO()) as output:
                self.assertFalse(publish_status(path,{'epoch':2}))
            self.assertEqual(json.loads(path.read_text()),{'epoch':1})
            pending=list(Path(tmp).glob('*.pending'))
            self.assertEqual(len(pending),1)
            self.assertEqual(json.loads(pending[0].read_text()),{'epoch':2})
            self.assertIn('STATUS_WRITE_WARNING',output.getvalue())

    def test_non_lock_failure_is_not_retried(self):
        with patch('training_io.os.replace',side_effect=FileNotFoundError('missing')), \
             patch('training_io.time.sleep') as pause:
            with self.assertRaises(FileNotFoundError):replace_file('missing','target')
            pause.assert_not_called()

    @unittest.skipUnless(os.name=='nt','Windows sharing semantics')
    def test_actual_windows_reader_without_delete_sharing_can_close_during_retry(self):
        from ctypes import wintypes
        kernel=ctypes.WinDLL('kernel32',use_last_error=True)
        create=kernel.CreateFileW
        create.argtypes=(wintypes.LPCWSTR,wintypes.DWORD,wintypes.DWORD,ctypes.c_void_p,wintypes.DWORD,wintypes.DWORD,wintypes.HANDLE)
        create.restype=wintypes.HANDLE
        close=kernel.CloseHandle;close.argtypes=(wintypes.HANDLE,);close.restype=wintypes.BOOL
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'state.json';path.write_text('{"epoch":1}')
            handle=create(str(path),0x80000000,1,None,3,0,None)
            self.assertNotEqual(handle,ctypes.c_void_p(-1).value)
            release=threading.Timer(.12,lambda:close(handle));release.start()
            try:atomic_json(path,{'epoch':2})
            finally:release.join()
            self.assertEqual(json.loads(path.read_text()),{'epoch':2})


if __name__=='__main__':unittest.main()
