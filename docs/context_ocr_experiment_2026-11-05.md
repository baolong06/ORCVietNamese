# Continued OCR improvement: residual visual depth and self-attention

## Objective and evidence

The completed masked-normalization repair selected CER 7.7567%, WER 24.6916%,
exact 51/574 development lines. Padding behavior is now consistent but the
development accuracy remains insufficient. The new experiment changes model
capacity while keeping the data, references, CTC decoder and augmentation
fixed, so it can be compared with that checkpoint.

Research consulted:

- [UIT-HWDB](https://arxiv.org/pdf/2211.05407): line-level BiCRNN and
  TransformerOCR outperform its word-oriented CRNN baseline; scrawled
  characters and rare numbers remain difficult. Its language-model suggestion
  is future work and does not authorize attributing improved OCR scores to an LLM.
- [Puigcerver, 2017](https://www.jpuigcerver.net/pubs/jpuigcerver_icdar2017.pdf):
  combines convolutional features, deeper bidirectional recurrent processing,
  CTC, dropout and image distortion. Our model is an adaptation, not this exact
  architecture or a reproduction of its published metrics.
- [Kang et al., 2020](https://arxiv.org/abs/2005.13044): visual attention and
  learned sequence context for handwriting. The attention here consumes only
  visual features, with CTC output; it is not their full encoder-decoder model.
- [He et al., residual learning](https://arxiv.org/abs/1512.03385): motivates
  adding learnable residual capacity while preserving an already learned
  mapping. This is an architectural rationale, not proof of improved OCR.

## Model

`training/context_htr.py` adds two 2D residual blocks after the third and fourth
CNN pooling stages. Each block contains two 3x3 convolutions and masked
GroupNorm. There are nine visual convolutions instead of five. Two learned
self-attention blocks follow the existing BiLSTM. Each uses four heads,
256-dimensional features, a 512-dimensional feedforward layer, per-position
LayerNorm, positional encoding and a key-padding mask.

New residual output projections start at zero. Loading the preceding model
therefore preserves its complete function at initialization. This is verified
by tests and by equality of all 574 validation predictions before training.
The new branches receive nonzero finite gradients and remain invariant to
added padding after their weights become nonzero.

The candidate has 3,615,668 parameters. It is a visual CNN–BiLSTM–attention–CTC
model, without a text decoder, external language-model score, API or LLM.
Greedy CTC is the primary metric. All components are learned from image-label
pairs; attention does not receive ground-truth text as input.

## Data and training

The source is the completed masked HTR's selected checkpoint. No historical
SVTR weights are used. `training/train_context_htr.py` verifies the alphabet
and train/validation manifest hashes before loading data from
`ocr-training-20261104-v2/data` (5,475 train lines, 574 development lines).
It does not load test. Known questionable validation labels remain fixed;
they need a separate versioned audit, not changes during model selection.

A separate visual spot check inspected three training examples selected for
high character density from a fixed 500-line training probe. Their contact
sheet and selection metadata are saved as `training_label_spotcheck.png` and
`training_label_spotcheck.json` in the new artifact folder. This small check
does not establish dataset-wide label correctness and makes no label edits.

The first controlled run keeps the existing safe image crop, height 80,
width cap 1536, mild brightness/contrast changes and padding-invariant
normalization. There is no numerical oversampling, synthetic text or new
geometric augmentation in this architecture comparison.

Configuration: up to 12 epochs, early stopping after 5 epochs without lower
development CER; AdamW; new-branch LR 1e-4, base LR 1e-5; cosine decay;
microbatch 4, accumulation 2 with correct sample weighting for a partial
group; global gradient clip 5; Paddle O1 mixed precision. Temperature is
checked before each accumulation group with threshold 80°C and pauses below
77°C, plus a 0.1-second microbatch delay. Software polling is not a hardware
temperature cap; actual telemetry remains necessary.

Artifacts: `E:/AI_thucchien/Baitaplon/ocr-context-20261105/context-v1`, with
source snapshots, hashes, baseline predictions, all epoch predictions,
checkpoints, optimizer state, best metrics and the final result. The source
checkpoint is preserved and remains selected if training produces no lower
CER. This is not an unattended resume; a failed run is reported as failed,
and existing output directories are never silently overwritten.

The technical smoke test used 16 training and 16 validation lines, finite CTC
backpropagation, checkpoint save/load and single/batch consistency. Its score
is not a quality benchmark or a basis for choosing settings.

## Independent augmentation trial queued after the architecture run

Because the earlier runs have a large train/development error gap, a second
ablation targets image variability. `htr_augmentation.py` applies mild rotation
(+/-0.9 degrees), shear (+/-0.04) and horizontal scale (0.9–1.1), with an
expanded white canvas so the affine step does not clip original corner bounds.
It resizes back to height 80 and rounds width to the CTC stride. There is no
random erasing, binarization or strong stroke morphology. A geometric sample
that lacks enough CTC steps falls back to the original training image. This
constraint uses labels only during supervised training, not inference.

The operation is training-only; validation and real inference keep the same
deterministic preprocessing. Tests verify white background and retained ink,
and show validation batches have no random geometry. This test is inspired by
handwriting augmentation in Puigcerver's study, not a reproduction of its
specific distortion pipeline.

`continue_ocr_experiments.py` waits for normal completion of `context-v1`, then
launches `augmentation-v1` from the same preceding masked HTR checkpoint,
without residual/attention additions. Thus the two trials isolate architecture
and augmentation instead of changing both at once. The second run is bounded
to 8 epochs with patience 4 and LR 3e-5. It uses the same 5,475 training lines,
574 development references, alphabet and greedy CTC. It does not train two full
models concurrently on the RTX 2070 or load the official test. The technical
16-image smoke result is not a reported quality comparison.

The coordinator records `experiments_status.json` while waiting/training and
`experiments_summary.json` only after both runs complete successfully. Source
snapshots inside each run distinguish the versions. It will not silently
overwrite an existing augmentation experiment or restart failed training.

## Evaluation and delivery

`eval_htr.py` and `infer_htr.py` use the architecture type recorded in provenance,
so inference does not require a reference transcript. The final selected model
is evaluated at batch sizes 1 and 4, and mismatching predictions fail explicitly.
`watch_refinement.py --kind context` updates a local progress report and, after
completion, computes paired validation error strata and document bootstrap.
It sends no messages, performs no test evaluation, and does not change the web.

Model selection uses validation CER; WER, exact match and digit-containing
line errors are also reported. This repeatedly used validation set supports
development comparisons only. A fresh, independently collected handwriting
test is needed before an independent generalization claim.
