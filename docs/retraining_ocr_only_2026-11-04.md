# OCR-only training on the RTX 2070 Super

The user requested paper-informed retraining with the dataset inside this
project, on the local RTX 2070, without the web LLM layer. This experiment
learns image-to-character prediction with CTC and scores greedy output directly.

## Research and decisions

- [UIT-HWDB](https://arxiv.org/abs/2211.05407) motivates preserving Vietnamese
  accents and letter marks. Line, word and paragraph images share source
  documents and must share partition boundaries.
- [CRNN](https://arxiv.org/abs/1507.05717) supports an image feature extractor,
  bidirectional recurrent sequence model and CTC transcription.
- [Puigcerver, ICDAR 2017](https://www.jpuigcerver.net/pubs/jpuigcerver_icdar2017.pdf)
  provides a computationally practical CNN + one-dimensional BLSTM approach to
  handwriting. Its reported RMSProp learning rate of 0.0003 informs the starting
  learning rate here. The architecture below is an adaptation, not an exact
  reproduction of its network or published scores.
- [SVTR](https://arxiv.org/abs/2205.00159) remains the historical visual model
  baseline. Its existing local checkpoint has historical data exposure, so its
  development score must be distinguished from a fresh initialization.
- [TrOCR](https://arxiv.org/abs/2109.10282) was considered as an encoder-decoder
  alternative. The first run uses a compact CTC recognizer to make direct
  visual learning and memory usage easy to verify on an 8 GB card.

## Data

`training/prepare_manifests.py` regenerates the source-group-safe line split
from `dataset/UIT_HWDB_line/UIT_HWDB_line` in this project. It hashes images,
keeps official test, excludes connected training sources, and reserves
development source groups. This run has 5,475 training lines, 574 development
lines and 201 official test lines; 1,023 historical training lines are excluded
for source overlap with test.

`training/prepare_htr.py` inherits those exact source boundaries for word
crops from `dataset/UIT_HWDB_word/UIT_HWDB_word`. It excludes training word
images with hashes present in held-out word sets and deduplicates training
word hashes. The alphabet is a fixed inventory of Vietnamese letters/diacritics,
ASCII letters and digits, augmented by punctuation observed in training lines
and words. It is NFC-normalized and contains a single space plus a separate
blank. It does not harvest heldout vocabulary. Rare inventory characters with
no positive examples in training are recorded and remain an accuracy limitation.
Image-label existence and OOV checks fail explicitly; this is not a claim of
exhaustive visual transcription review.

Paragraph crops are excluded from this single-line CTC run because multiline
recognition needs layout or a separate reading-order model. They are not an
independent extra corpus of writers/documents.

## Model and training

`training/train_htr.py` implements five small convolution blocks with
GroupNorm, two 128-unit bidirectional LSTM layers, dropout and a character head.
Height is 80. A preflight found 5 CTC-infeasible line crops at height 48, one at
64, and none at 80 across training/development data. Input width uses image
geometry only; the target length is checked but never used to resize the input.
Horizontal downsampling is only 4x. Aspect ratio is preserved up
to the configured cap, with a conservative vertical crop retaining at least
98% of detected ink. No adaptive background subtraction or random erasing is
used. Augmentation only changes brightness/contrast mildly in the first run.

The model is randomly initialized: no historical UIT checkpoint, text language
model, pretrained text decoder or API is used. Word-crop pretraining followed
by line fine-tuning is an engineering curriculum to learn character alignment
before long sequences; it is not claimed as a reproduced result from a paper.
Right padding is white, per-image lengths are passed to BLSTM and CTC, and
minimum CTC steps account for repeated target characters. CTC losses are
normalized by target length before averaging to limit domination by long lines.

Default configuration: 3 word epochs followed by at most 40 line epochs,
AdamW learning rate 3e-4 with cosine decay within stages, weight decay 1e-4,
global gradient clipping at 5, Paddle O1 AMP, word batch 48, line batch 8,
word width cap 384 and line width cap 1536. These are experiment settings,
not a guarantee of convergence or better performance.

Every epoch saves weights, optimizer state, line validation predictions,
corpus CER/WER, exact match, and a 64-line train probe. Best checkpoint selection
uses line validation CER. A tiny real-data smoke run verifies the GPU path and
finite backpropagation before the full run. The runner pauses training at the
configured GPU temperature threshold and resumes after cooling.

`--resume` resumes from the latest completed epoch and optimizer state. It is
an epoch-boundary resume, not a bitwise reproduction of an interrupted minibatch
or RNG trajectory. An existing run is not silently overwritten without it.

## Evaluation contract

The primary decoder is greedy CTC. There is no beam language-model score and
no LLM correction in either training or reported metrics. Training loss and
train-probe CER must be checked together with development CER/WER/exact match.
A result worse than the original baseline is reported honestly. The official
test is not used to tune settings or select epochs, and the web model is not
replaced merely because a training job finishes.

Run artifacts are stored outside tracked source at
`E:/AI_thucchien/Baitaplon/ocr-training-20261104-v2`, with hashes, arguments,
GPU model and data provenance. The original demo checkpoints are preserved.

The active run is `htr-cnn-bilstm-h80`. Its first completed word epoch and
subsequent completed epochs are recoverable from `latest.pdparams` and
`latest.pdopt`. A thermal-control revision resumed from the first completed
word epoch, discarding the unfinished part of the next epoch; both code
snapshots and provenance files are preserved. The active threshold is 84°C,
checked every ten batches, resuming below 81°C. Short excursions between
polls are recorded; this polling mechanism is not a hardware temperature cap.

`finish_htr.py` watches this training process. It refreshes `REPORT.md` after
completed epochs and, only after successful training termination, evaluates
the checkpoint selected by line validation on the official test once. Failure
or interruption is recorded in `supervision.json` without treating the run as
complete. It never installs the checkpoint into the web app or sends messages.

To inspect progress, read the active run's `REPORT.md`, `history.json` and
`supervision.json`, and the parent folder's `train-h80.stdout.log`. A run marked
`running` has no final performance conclusion. Initialization from random
weights is deliberately distinct from the earlier SVTR continuation trials.

## Commands

All commands run from the project root. The verified CUDA interpreter is
`E:/AI_thucchien/Baitaplon/ocr-train-env/Scripts/python.exe`; the web `.venv`
contains CPU Paddle and must not be used for this training.

```powershell
E:/AI_thucchien/Baitaplon/ocr-train-env/Scripts/python.exe training/train_htr.py `
  --data E:/AI_thucchien/Baitaplon/ocr-training-20261104-v2/data `
  --output E:/AI_thucchien/Baitaplon/ocr-training-20261104-v2/htr-cnn-bilstm-h80 `
  --word-epochs 3 --line-epochs 40 --max-temperature 84 --padding-mode legacy --resume
```

Use `--resume` only when continuing an existing stopped run; never launch a
second trainer against the output directory of a running process. For a new
experiment, use a new output directory and omit `--resume`.

After checkpoint selection, unlabeled image inference uses no reference text:

```powershell
E:/AI_thucchien/Baitaplon/ocr-train-env/Scripts/python.exe training/infer_htr.py `
  --run E:/AI_thucchien/Baitaplon/ocr-training-20261104-v2/htr-cnn-bilstm-h80 `
  --image C:/path/to/line.jpg
```
