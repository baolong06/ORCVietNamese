# Improved OCR model: full training from scratch

The user explicitly requested training the improved architecture itself rather
than continuing the earlier short adaptations. This run initializes the entire
residual CNN–BiLSTM–visual-attention–CTC network randomly. No checkpoint is read
on the initial launch, and every one of its 3,615,668 parameters is trainable.
The training provenance records `source_checkpoint: null` and retains the
random initialization weights for inspection.

## Model and data

The architecture is the previously validated `ContextHTR`: nine convolutions
including two residual blocks, two bidirectional LSTM layers, two masked visual
self-attention blocks, and a character CTC head. Residual output projections
start at zero as a residual-network initialization, not as frozen parameters.
They and the rest of the network receive gradients during end-to-end training.
This is an adapted architecture, not an exact reproduction of TransformerOCR
or the original BiCRNN paper. See the earlier paper review and architecture
experiment documents for sources and limitations.

The same source-group-separated dataset inside this project is used: 83,614
training word images, 5,475 training line images and 574 development lines.
A fixed 1,024-word development probe monitors character learning during word
pretraining. Its sample is deterministic and comes only from word validation.
The alphabet, file paths, normalization and existing train/validation hashes
are checked before training. The official test manifest is not read by this
runner. Paragraph crops are not independent extra data and are excluded from
single-line recognition.

Input height is 80, word width cap 384 and line width cap 1536. Padding is
excluded from spatial normalization and attention. Widths and batch ordering
come only from images. Labels are used only as supervised targets and to reject
CTC-infeasible training geometry. Training-only augmentation applies mild affine
variation with an expanded white canvas and brightness/contrast; validation
images use deterministic preprocessing. Locked labels remain unchanged.

## Training schedule

- Word stage: 5 complete passes through all 83,614 training word images;
  AdamW peak LR 3e-4, one-epoch warmup, cosine decay, microbatch 16 with three
  accumulation steps (effective batch 48, weighted correctly for the last group).
- Line stage: at most 60 complete passes through all 5,475 training lines;
  peak LR 2e-4, two-epoch warmup, cosine decay, microbatch 4 with two accumulation
  steps (effective batch 8). All layers continue learning; no backbone freeze.
- The word-stage checkpoint with lowest word-development CER initializes the
  line stage of this same run. This is a curriculum within a model trained from
  random weights, not loading the previously trained HTR/SVTR checkpoint.
- Line training waits at least 20 epochs before early stopping is allowed,
  then stops after 12 consecutive epochs without lower line-development CER.
  These are convergence safeguards, not a promise to achieve a target accuracy.
- CTC is computed in float32 with per-target-length normalization; network
  forward uses O1 AMP; global gradient clipping is 5. Greedy CTC CER, WER and
  exact lines are reported without any language-model or LLM correction.

The GPU is the local NVIDIA GeForce RTX 2070 Super, 8 GB. Temperature is checked
before each accumulation group; threshold 80°C, resume below 77°C, plus a short
microbatch pacing delay. Polling is not a hardware temperature cap.

## Checkpoints and reproducibility

Each completed epoch saves an atomic `latest_state.pdparams` containing model,
optimizer accumulators, AMP scaling state and progress. Paddle accumulator names
are remapped through logical model parameter keys, because generated names can
change when optimizers are reconstructed. A regression test compares the next
optimizer update before/after reload. Per-epoch seeds make a restarted epoch's
data/augmentation order reproducible in the pinned runtime; this is not a claim
of cross-hardware bitwise determinism or recovery of an unfinished minibatch.

`--resume` requires the same config, source hashes, alphabet and manifest hashes;
it refuses a live trainer or a completed run. Source snapshots, provenance,
initial random weights, per-epoch predictions and the best checkpoint are kept.
Training errors explicitly set `status.json` to failed and preserve any complete
epoch state. `before_validation.pdparams` also preserves the last trained weights
if validation itself fails, though it is not a complete optimizer resume point.

At completion, the selected checkpoint is checked at batch sizes 1 and 4. A
prediction mismatch fails the final consistency check. `result.json` confirms
normal completion. Local reporting scripts compare with the previous
augmentation model (development CER 7.4635%, WER 24.0208%, exact 42/574), without
loading those weights into training or rerunning the official test. This reused
development set cannot support an independent generalization claim.

## Execution and artifacts

Runner: `training/train_context_scratch.py`.

Artifacts: `E:/AI_thucchien/Baitaplon/ocr-context-from-scratch-20261105/run-01`.
Parent logs: `train.stdout.log` and `train.stderr.log`.
Progress: `run-01/status.json`, `history.json`, `best_metrics.json` and `REPORT.md`.

The tiny technical smoke run uses a separate directory and is not a quality
benchmark. The full job uses all rows above. An initially blank prediction or
high CER from random initialization is expected; progress must be assessed
using completed-stage development results, not early training loss alone.

No web model is replaced automatically, and no messages are sent by the local
progress watcher. The original demo and all prior experiment weights remain
available for comparison.
