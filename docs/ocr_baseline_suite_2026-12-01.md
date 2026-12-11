# Four image-only OCR baselines against ContextHTR

The user requested 3–4 additional OCR models, excluding LLMs, for comparison
with the trained ContextHTR. Four independent architectures and a full training
queue are implemented. Their completed-model scores are pending real training;
passing a smoke run is not reported as a trained benchmark result.

| Model | Visual sequence encoder | Parameters, 212 CTC classes | Initial state |
| --- | --- | ---: | --- |
| Existing ContextHTR | Residual CNN, 2 BiLSTM, 2 visual attention blocks | See pinned provenance | Completed, selected line epoch 58 |
| CNN–BiLSTM–CTC | Shared 5-block CNN, 2 bidirectional LSTM layers | 1,602,356 | Random; full training started |
| CNN–BiGRU–CTC | Shared 5-block CNN, 2 bidirectional GRU layers | 1,404,724 | Random; queued |
| CNN–TCN–CTC | Shared CNN, 4 temporal residual blocks, dilation 1/2/4/8 | 2,390,836 | Random; queued |
| CNN–Transformer–CTC | Shared CNN, 4 visual encoder blocks, dimension 256, 4 heads | 3,445,556 | Random; queued |

These are controlled compact implementations, not exact reproductions of
published systems. CRNN-style recurrent recognition is informed by
[Shi et al.](https://arxiv.org/abs/1507.05717), gated sequence units by
[Cho et al.](https://arxiv.org/abs/1406.1078), dilated temporal convolutions by
[Bai et al.](https://arxiv.org/abs/1803.01271), and visual self-attention by
[Vaswani et al.](https://arxiv.org/abs/1706.03762). The TCN here is noncausal
because all image pixels are available. The Transformer processes only image
features; it has no pretrained text model or autoregressive text decoder.

## Common protocol

- Paddle GPU 3.2.2 in `E:/AI_thucchien/Baitaplon/ocr-train-env`; verified RTX 2070 Super, 8 GB.
- Each architecture starts from random weights with seed 20261105, without loading ContextHTR weights.
- Same locked line split as the reference: 5,475 train, 574 validation. Word pretrain uses 83,614 train images and the same fixed 1,024-word development probe.
- Five word epochs followed by at most 60 line epochs; minimum 20 line epochs and patience 12. Best word checkpoint starts line training; checkpoint selection uses validation only.
- Same alphabet (211 symbols plus CTC blank), height 80, max word width 384 and line width 1536. Geometry is image-derived, without label-dependent stretching.
- Same augmentation, optimizer, learning-rate schedule, batches and accumulation as the reference. Compute budgets/FLOPs and parameter counts are not equal; one seed does not establish significance.
- Greedy CTC for every reported score. **No LLM, embeddings, N-gram, lexicon or external decoder** in training or evaluation.
- Only after checkpoint selection, evaluate the fixed historical 201-line test. This split has been used before and is not a new independent test set. Its scores do not influence training or model selection.

The suite checks data hashes against the pinned reference provenance before
starting. It snapshots source files and records their hashes plus all protocol
settings. Models run sequentially on one GPU, with thermal throttling and
complete-epoch model/optimizer/AMP checkpoints for resume. A failure stops the
queue rather than silently continuing with missing results.

## Validation and actual execution

Architecture tests passed for all four: finite CTC gradients, actual parameter
updates, checkpoint round trips, and invariance of valid logits to right padding
and batch companions. The existing ContextHTR and optimizer-resume tests also
passed (nine tests total). Each architecture then completed a small real GPU
run with one word epoch and one line epoch; all had zero batch/single prediction
mismatches. Those are preflight artifacts only.

The full queue was started separately at:

`E:/AI_thucchien/Baitaplon/ocr-baselines-20261201`

Its `protocol.json` has `smoke=false`. The first full run is `crnn_lstm_v1`,
which has loaded all 83,614 word images and is performing optimizer steps.
The remaining three runs are queued. Final CER/WER for these four models are
not yet available.

An earlier startup omitted the intended smoke flag. It was stopped during
initial validation before training updates; the preserved folder
`ocr-baselines-smoke-20261201` is not part of the suite. The corrected preflight
folder is `ocr-baselines-preflight-20261201`. Neither is exposed on the web.

## Comparison and web behavior

`GET /api/comparison` reports five rows with model status, parameter count and
completed CER/WER. It does not expose local paths or logs. Pending-model scores
remain empty. The existing reference row uses raw ContextHTR metrics:
validation CER 4.7743%, WER 15.5269%; historical test CER 7.6477%, WER 22.1557%.

Only completed full runs can become selectable. The loader requires matching
split/checkpoint identities, no LLM/LM, zero batch/single mismatches and completed
test evaluation. Smoke runs cannot be promoted. The inference worker verifies
the expected checkpoint hash before loading weights.

The demo defaults to **OCR thuần · không LLM** for comparison. The four baselines
also enforce this at the backend even if a client requests LLM assistance. The
existing ContextHTR may still use its text-only LLM demo when the checkbox is
explicitly disabled. The result panel remains a single transcription.

## Commands

```powershell
# Full run: does not use --smoke.
E:/AI_thucchien/Baitaplon/ocr-train-env/Scripts/python.exe training/run_baseline_suite.py --data E:/AI_thucchien/Baitaplon/ocr-training-20261104-v2/data --reference models/context-htr-epoch58 --output E:/AI_thucchien/Baitaplon/ocr-baselines-20261201

# Resume only after verifying the previous supervisor/trainer are stopped.
# Use the saved source snapshot to preserve the original protocol.
E:/AI_thucchien/Baitaplon/ocr-train-env/Scripts/python.exe E:/AI_thucchien/Baitaplon/ocr-baselines-20261201/source/run_baseline_suite.py --data E:/AI_thucchien/Baitaplon/ocr-training-20261104-v2/data --reference E:/AI_thucchien/Baitaplon/Recognizing-Vietnamese-handwriting/models/context-htr-epoch58 --output E:/AI_thucchien/Baitaplon/ocr-baselines-20261201 --resume
```

The queue remains a normal local process. Turning off the computer interrupts
training; it is not a cloud training job. Completed-epoch state is preserved.
