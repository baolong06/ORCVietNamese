from pathlib import Path
import random
import tempfile
import unittest

from htr_augmentation import AffineImages, affine_image
from train_htr import cv2, np


class AugmentationTests(unittest.TestCase):
    def test_affine_preserves_white_background_and_keeps_ink_inside_canvas(self):
        image = np.full((80, 400), 255, np.uint8)
        image[15:65, 20:380] = 0
        for seed in range(8):
            changed = affine_image(image,1536,random.Random(seed))
            self.assertEqual(changed.shape[0],80)
            self.assertEqual(changed.shape[1]%4,0)
            self.assertGreater(int((changed<80).sum()),9000)
            self.assertGreater(float(changed[0].mean()),250)
            self.assertGreater(float(changed[-1].mean()),250)

    def test_validation_batch_has_no_geometry_augmentation(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"word.png"
            image=np.full((80,120),255,np.uint8)
            image[15:65,20:100]=0
            cv2.imwrite(str(path),image)
            dataset=AffineImages([(str(path),"ab")],{"a":1,"b":2},1536)
            first=dataset.batch([0],False)[0].numpy()
            second=dataset.batch([0],False)[0].numpy()
            np.testing.assert_array_equal(first,second)


if __name__=="__main__":
    unittest.main()
