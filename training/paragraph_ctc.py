"""Image-only paragraph line extraction and full-transcript CTC, shared by all OCR models.

This is an explicit segmentation pipeline, not an end-to-end learned layout
model. No reference text is available to the segmentation or forward pass.
"""
import cv2
import numpy as np
from scipy.signal import find_peaks


def paragraph_lines(gray, height=80, max_width=1536):
    if gray.ndim != 2 or min(gray.shape) < 2:
        raise ValueError('Paragraph must be a nonempty grayscale image')
    _, ink = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
    counts = (ink > 0).sum(axis=1)
    if not counts.any():
        raise ValueError('Paragraph has no detectable writing')
    scale = gray.shape[1] / 2048.
    profile = cv2.GaussianBlur(counts.astype('float32')[:, None], (1, 0), max(1., 5 * scale))[:, 0]
    peaks, _ = find_peaks(profile, distance=max(12, round(50 * scale)),
                          prominence=max(3., float(np.quantile(profile, .9)) * .02))
    if not len(peaks): peaks = np.array([int(np.argmax(profile))])
    # Every source row belongs to exactly one band; no ink is discarded.
    valleys = [int(first + np.argmin(profile[first:second + 1])) for first, second in zip(peaks, peaks[1:])]
    boundaries = [0] + valleys + [gray.shape[0]]
    lines = []
    for top, bottom in zip(boundaries, boundaries[1:]):
        crop = gray[top:bottom]
        occupied = np.flatnonzero((ink[top:bottom] > 0).any(axis=0))
        if occupied.size:
            left, right = max(0, int(occupied[0])-4), min(gray.shape[1], int(occupied[-1])+5)
            crop = crop[:, left:right]
        width = max(16, min(max_width, int(np.ceil(height * crop.shape[1] / crop.shape[0]))))
        width = int(np.ceil(width / 4) * 4)
        lines.append(cv2.resize(crop, (width, height)))
    return lines


def read_paragraph(path, height=80, max_width=1536):
    gray = cv2.imdecode(np.fromfile(path, dtype='uint8'), cv2.IMREAD_GRAYSCALE)
    if gray is None:
        raise ValueError(f'Unreadable paragraph image: {path}')
    return paragraph_lines(gray, height, max_width)


def paragraph_logits(model, lines, classes, space_id):
    from train_htr import paddle
    parts = []
    for index, pixels in enumerate(lines):
        image = paddle.to_tensor((1. - pixels.astype('float32') / 127.5)[None, None])
        lengths = paddle.to_tensor([pixels.shape[1] // 4], dtype='int64')
        logits = model(image, lengths)
        if index:
            # A reading-order line break represents a space, not a predicted word.
            boundary = np.full((1, 3, classes), -20., dtype='float32')
            boundary[0, 0, 0] = boundary[0, 2, 0] = 20.
            boundary[0, 1, space_id] = 20.
            parts.append(paddle.to_tensor(boundary).astype(logits.dtype))
        parts.append(logits)
    return paddle.concat(parts, axis=1)
