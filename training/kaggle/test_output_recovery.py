import io
from pathlib import Path
import tempfile
import unittest
import zipfile

from output_recovery import recover_output


class RecoveryTests(unittest.TestCase):
    def test_wrapped_checkpoint_and_source_are_recovered_without_image_dataset(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            state=io.BytesIO()
            with zipfile.ZipFile(state,'w') as z:
                z.writestr('context_htr_v1/history.json','[]')
                z.writestr('_frozen_source/train_full_corpus.py','print(1)')
            with zipfile.ZipFile(root/'_output_.zip','w') as z:
                z.writestr('state.zip',state.getvalue())
                z.writestr('session_result.json','{"status":"checkpointed_session"}')
                z.writestr('source/worker.py','print(2)')
                z.writestr('dataset/image.jpg',b'pixels')
            self.assertTrue(recover_output(root))
            self.assertTrue((root/'source/train_full_corpus.py').exists())
            self.assertTrue((root/'source/worker.py').exists())
            self.assertFalse((root/'dataset/image.jpg').exists())

    def test_partial_zip_does_not_count_as_a_recovered_checkpoint(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);(root/'_output_.zip').write_bytes(b'PK')
            self.assertFalse(recover_output(root))


if __name__=='__main__':unittest.main()
