"""Mild, training-only affine variation with expanded white canvas and no erasing."""
import math
import random

from train_htr import Images, cv2, np


def affine_image(image, max_width, rng=random):
    height, width = image.shape
    angle = math.radians(rng.uniform(-0.9, 0.9))
    shear = rng.uniform(-0.04, 0.04)
    stretch = rng.uniform(0.9, 1.1)
    rotation = np.array([[math.cos(angle), -math.sin(angle)],
                         [math.sin(angle), math.cos(angle)]], dtype=np.float32)
    linear = rotation @ np.array([[stretch, shear], [0., 1.]], dtype=np.float32)
    corners = np.array([[0,0],[width-1,0],[0,height-1],[width-1,height-1]], dtype=np.float32) @ linear.T
    lower, upper = corners.min(axis=0), corners.max(axis=0)
    extent = np.ceil(upper-lower).astype(int) + 3
    transform = np.concatenate([linear, (1-lower)[:, None]], axis=1)
    warped = cv2.warpAffine(image, transform, (int(extent[0]), int(extent[1])),
        flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=255)
    target_width = min(max_width, max(16, math.ceil(height * warped.shape[1] / warped.shape[0])))
    target_width = min(max_width, math.ceil(target_width / 4) * 4)
    return cv2.resize(warped, (target_width, height))


class AffineImages(Images):
    def batch(self, indices, augment):
        images = list(self.loader.map(self.get, indices))
        if augment:
            varied = []
            for i, image in zip(indices, images):
                candidate = affine_image(image, self.width) if random.random() < 0.7 else image
                label = self.rows[i][1]
                required = len(label) + sum(a == b for a,b in zip(label,label[1:]))
                # CTC feasibility is a training constraint, never an inference resize rule.
                varied.append(candidate if candidate.shape[1] // 4 >= required else image)
            images = varied
        return self.collate(images, indices, augment)
