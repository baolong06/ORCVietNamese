# Restart all five models on word, line and paragraph data

This protocol replaces the four-baseline word/line queue at the user's request.
The previous queue was stopped; its checkpoints are preserved. All five models,
including ContextHTR, start again from random initialization in a new run folder.
No LLM, embedding model, N-gram or lexicon participates in training or scoring.

## Complete current dataset inventory

All 119,162 JPGs were decoded, matched to their current labels, hashed and
assigned to a source-group split. No image was omitted from the manifests.
This is an automatic integrity check, not a claim that all labels were visually
verified by a person.

| Level | Train | Validation | Test | Total |
|---|---:|---:|---:|---:|
| Word | 83,614 | 9,111 | 18,020 | 110,745 |
| Line | 5,475 | 574 | 1,224 | 7,273 |
| Paragraph | 860 | 93 | 191 | 1,144 |
| **Total** | **89,949** | **9,778** | **19,435** | **119,162** |

All crops from the same source group stay together across all three levels.
Original test documents remain held out. Previously excluded training documents
overlapping the test sources now belong to the heldout test group, so they are
accounted for without leaking into learning. This is why the combined test is
larger than the historical 201-line test. It is not a newly collected independent
test. Exact image hashes and document groups do not cross partitions.

The local snapshot is
`E:/AI_thucchien/Baitaplon/ocr-full-corpus-20261202/data-v2`.
`all.jsonl` records every sample, kind, source, image checksum and split.
`summary.json` pins all manifest hashes; the trainer checks them before learning.
Images and original label files are unchanged.

## Paragraph recognition

The previous line models cannot simply resize a multi-line paragraph to one
80-pixel-high image. This implementation uses a shared, explicit segmentation
pipeline for all five architectures:

1. Detect horizontal text bands using only the image's smoothed ink projection.
2. Assign each source row to a band and normalize the extracted line images.
3. Run the same visual recognizer on each line in top-to-bottom reading order.
4. Concatenate valid character logits with fixed blank/space boundary frames.
5. Train against the **whole paragraph transcript with one CTC objective**.

No transcript chooses the band boundaries, line count or image dimensions.
There are no inferred per-line reference labels. Paragraphs remain full
paragraph training examples; the loss backpropagates through all extracted lines.
This is a segmentation-based paragraph recognizer, not a reproduced Vertical
Attention Network or a learned end-to-end layout model. Band detection can make
mistakes and is included in paragraph CER/WER.

All 1,144 paragraph geometries were checked for CTC feasibility without changing
their dimensions using label lengths. Detected line counts range from 1 to 12.
The largest training strip has 4,641 time steps, 12 image lines and a 712-character
label. The longest text label has 715 characters.

The Paddle CUDA warp-CTC kernel rejected a long target during the capacity test.
For paragraph examples, the exact CTC computation and its logit gradient are
therefore computed on CPU and returned to the GPU using a custom autograd bridge.
The visual network, its parameter gradients and AdamW updates remain on the RTX
2070 Super. The complete label is retained. Tests compare both loss and scaled
gradients against native CTC. A naive `Tensor.cpu()` copy detached the autograd
edge during development; that approach was discarded and is not used by the
full training queue.

## Five fixed experiments

- `context_htr_v1`: residual CNN, BiLSTM and visual self-attention.
- `crnn_lstm_v1`: CNN, bidirectional LSTM and CTC.
- `crnn_gru_v1`: CNN, bidirectional GRU and CTC.
- `cnn_tcn_v1`: CNN, noncausal dilated temporal convolution and CTC.
- `cnn_transformer_v1`: CNN, visual Transformer encoder and CTC.

Every model starts from random weights, seed 20261202. The alphabet is the same
211 symbols plus CTC blank. Word pretraining is five full epochs. It is followed
by **60 fixed joint epochs**; each joint epoch consumes every one of the 5,475
training line images and 860 training paragraph images exactly once. Early
stopping and training-sample caps are disabled. Training coverage is asserted
at every epoch and recorded as `seen_by_kind` versus `expected_by_kind`.

Word microbatch is 16 with accumulation 3. Joint line microbatch is 4, paragraph
microbatch 1, with accumulation 2 and sample-weighted losses. Input height is 80,
word width cap 384 and per-line width cap 1536. AMP, AdamW, a warmup/cosine learning
rate schedule, gradient clipping and an 80-degree thermal threshold are shared.
These are compact controlled implementations; parameter/FLOP counts differ.

Word checkpoint selection uses the **full 9,111-word validation set**. Joint
selection minimizes macro CER across the full word, line and paragraph validation
sets. Validation is not reduced to a probe. The selected model is checked for
batch/single consistency and then evaluated separately on all three heldout
test sets. The final report contains 15 rows, one per model/level combination.

## Execution, supervision and notification

The full suite is running at
`E:/AI_thucchien/Baitaplon/ocr-full-suite-20261202`.
Its `protocol.json` has `smoke=false` and contains a frozen source snapshot plus
all data hashes. All five models completed small GPU pipeline checks separately;
those results are not benchmark metrics. The largest full-paragraph backward
pass also succeeded with finite gradients for every architecture.

The supervisor checks the child trainer every 10 seconds. A separate log monitor
reads actual stdout/stderr tails and maintains `monitor_status.json`,
`log_monitor_history.jsonl` and `PROGRESS.md`. Per-model status, logs, best weights
and complete-epoch optimizer/AMP state are retained. A failure stops the queue.

Windows notifications are sent on full completion or failure. The notification
API was tested successfully. At completion, `FULL_REPORT.md` contains all five
models' validation/test CER and WER for each level. Notifications run locally;
this does not create a scheduled Codex automation or promise an automatic future
chat message. While the suite runs it requests that Windows remain awake; the
request belongs to that process and is released when it exits.

```powershell
# New full run. Do not start a duplicate while the current queue is alive.
E:/AI_thucchien/Baitaplon/ocr-train-env/Scripts/python.exe training/run_full_suite.py --data E:/AI_thucchien/Baitaplon/ocr-full-corpus-20261202/data-v2 --output E:/AI_thucchien/Baitaplon/ocr-full-suite-20261202

# Resume from an epoch checkpoint after confirming the old processes stopped.
E:/AI_thucchien/Baitaplon/ocr-train-env/Scripts/python.exe E:/AI_thucchien/Baitaplon/ocr-full-suite-20261202/source/run_full_suite.py --data E:/AI_thucchien/Baitaplon/ocr-full-corpus-20261202/data-v2 --output E:/AI_thucchien/Baitaplon/ocr-full-suite-20261202 --resume
```

The web comparison table follows this new protocol and provides separate
word/line/paragraph metrics. The old line checkpoint remains explicitly labeled
as old for the working demo; it is not presented as a completed full-corpus run.
Only completed full runs with matching data/checkpoint identities become
selectable. These five models always bypass LLM assistance at the backend.

## Operational repair and resume on 2026-12-02

The supervisor stopped at 01:51 local time while ContextHTR was partway through
joint epoch 2. A Windows access/sharing failure on replacing `suite_status.json`
raised `PermissionError` and the supervisor terminated its child. This was an
artifact-publication failure, not nonfinite training loss or an unreadable model.
The error notification was accepted by Windows. No model had completed the full
65-epoch schedule, and the four baselines had not started.

The saved `latest_state.pdparams` was verified readable, with finite model
weights, optimizer state, AMP state and six completed epochs (five word, one
joint). Its SHA-256 before resume was
`ae2fad1db8fbe189dc0eddcc47b831d22a15d447a0b404da8ea591346cebd2cf`.
All weights/checkpoints and data were preserved. The incomplete joint epoch 2
is replayed from the last complete epoch checkpoint, retaining the same schedule
and per-epoch seeds.

The repair adds unique temporary status files, bounded retries for Windows
sharing/access violations, and nonfatal handling of telemetry writes. Actual
checkpoint publication still fails explicitly on permanent errors. The monitor
also tolerates log/report write errors. Web status now marks a failed supervisor's
active model as failed rather than displaying stale training state. Seven I/O
and optimizer-resume tests passed, including an actual Windows reader holding a
file without delete sharing; six comparison tests passed.

The prior frozen source, protocol, provenance and failure state were archived in
`operational_repairs/20261202-windows-status-lock/` inside the run. Its
`repair.json` records old/new source hashes and pre-resume checkpoint hashes.
Only operational source hashes were updated for the restart; model definitions,
loss, input preprocessing, manifest hashes and learning arguments were unchanged.
The resumed queue uses that repaired frozen snapshot. Later workspace-only
packaging edits do not modify the running snapshot.
