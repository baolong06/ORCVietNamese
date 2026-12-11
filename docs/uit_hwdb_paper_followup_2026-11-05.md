# UIT-HWDB paper review and measured OCR repairs — 2026-11-05

## What the paper establishes

Source: [Nguyen, Vo and Nguyen, UIT-HWDB, RIVF 2022](https://arxiv.org/pdf/2211.05407).
Read all six pages, including Table IV on page 4 and error examples on page 6.
The paper introduces a dataset construction method and benchmarks existing
recognizers; it does not introduce a single new recognizer architecture.

Table IV reports these line-level test results (percent):

| Paper baseline | CER | WER |
| --- | ---: | ---: |
| CRNN | 31.23 | 100.00 |
| BiCRNN | 11.76 | 30.94 |
| NRTR | 49.72 | 91.70 |
| TransformerOCR | 11.42 | 21.67 |
| AED | 12.53 | 35.31 |

The authors connect the difference between the word-oriented CRNN/NRTR and
the stronger line recognizers to visual backbone capacity. The most directly
applicable architectural directions are a more capable handwriting-oriented
CNN–BiLSTM–CTC or a visual encoder with learned attention over character
sequences. These are model components trained on images/transcripts, not an
external LLM correction layer.

TransformerOCR here is the model cited as Feng et al., reference [16],
*Scene Text Recognition via Transformer* (arXiv:2003.08077). It is not
Microsoft TrOCR (Li et al., arXiv:2109.10282). The referenced arXiv record
has a later withdrawn version; the historical description must not be treated
as a verified current reference implementation. A separate, relevant
handwritten-line attention study is [Kang et al., 2020](https://arxiv.org/abs/2005.13044).

The paper pads images while preserving scale. It reports a comparison of
constant/variable stroke-width dataset versions; that experiment does not
justify arbitrarily erasing strokes or applying strong morphology to input
images. It identifies rare numbers and badly scrawled characters as errors.
Its proposal to use pretrained language models is future work, not a measured
improvement in Table IV. This project continues to exclude LLMs from training
and evaluation as explicitly requested.

The paper names Damerau–Levenshtein CER/WER. Our primary historical metric is
corpus Levenshtein CER/WER with NFC references. Supplemental Damerau metrics
are now available in `training/analyze_htr_errors.py`; changing metric formulas
must not be presented as a learned improvement. Split construction, local
label corrections, decoder choices and aggregation details also differ, so
the paper's test scores and ours are descriptive context, not a controlled
ranking or a reproduction of its exact benchmark.

## Completed fresh-model run

`ocr-training-20261104-v2/htr-cnn-bilstm-h80` completed 3 word epochs and 32 line
epochs, stopping early after 8 line epochs without lower validation CER.
The checkpoint was selected at line epoch 24.

- Previously reported batch evaluation on 574 validation lines: CER 7.7918%,
  WER 24.6483%, exact 49/574.
- Previously completed evaluation on 201 official test lines: CER 11.5708%,
  WER 33.6660%, exact 14/201; greedy CTC, no LM or LLM.

Those saved results are preserved. A normalization defect discovered below
means batch results and standalone inference were not identical. They must
not be mixed with repaired-model scores as if the evaluation contract were
unchanged. The test set has already been reported for the earlier model, so
it is no longer an untouched dataset for repeated experimental decisions.
This follow-up only uses training/development data and does not rerun test.

## Confirmed implementation defect and repair

The compact CNN used `GroupNorm`, which includes spatial positions in its
normalization statistics. Batch collation extended shorter images with right
padding to the longest image. Therefore the normalization statistics of an
image changed when the amount of padding changed, even though BLSTM/CTC
received the correct sequence lengths.

Worse, `batches()` sorted by target-string length. Although input resizing did
not use the label, batch composition used a reference unavailable at real
inference time. Combined with padding-sensitive normalization, predictions
could indirectly depend on evaluation labels through the batch shape.

Measured on the old checkpoint, validation only:

- 293/574 predictions differed between the saved batch-8 evaluation and
  standalone batch-1 evaluation.
- Extending the right padding of a fixed image changed 15/20 predictions in a
  fixed random probe. No retraining or image-content change was involved.
- Standalone inference baseline: CER 7.9948%, WER 24.9188%, exact 50/574.

Applied fixes in `training/train_htr.py`:

1. `padding_mode="masked"` excludes invalid right-padding positions from
   GroupNorm moments and zeros invalid activations between convolution/pool
   operations. Checkpoint affine parameters remain compatible.
2. Batch grouping uses image-derived width only, never reference-text length.
3. New training defaults to masked normalization. Resuming legacy normalization
   requires explicit `--padding-mode legacy`; incompatible resumes fail.
4. Evaluation/inference load the mode from checkpoint provenance. Legacy
   checkpoint evaluation defaults to batch 1 so results correspond to actual
   standalone deployment. Masked checkpoints can use batches.

The untrained repair gives **identical 574/574 predictions** between masked
batch 8 and masked batch 1, and matches the old standalone baseline exactly.
This is a correctness repair, not an accuracy gain before fine-tuning.
Unit tests cover added padding, a longer batch companion, reference-independent
batch ordering, blank/repeated-label decoding, CTC feasibility, preservation
of filled strokes, and thermal hysteresis.

The old completed run and its source snapshots are unchanged. Updated scripts
may generate a different legacy batch layout than the old source; use the
recorded snapshots if reproducing those exact historical batch metrics.

## Controlled refinement now executed

`training/refine_htr.py` creates a separate candidate using the earlier
fresh-trained best checkpoint. It fine-tunes only the 5,475 training lines
with masked normalization, four epochs, LR 5e-5 with cosine decay, batch 8,
CTC and the existing mild photometric augmentation. There is no new external
pretraining, extra test data, numeric oversampling, new text decoder or LLM.
Keeping these choices fixed makes the first repair experiment interpretable.

The candidate is selected on the same 574 validation lines. Its baseline is
the standalone CER 7.9948%, not the old padding-dependent batch CER 7.7918%.
Final evaluation checks both batch sizes again. The runner keeps the original
checkpoint, records all predictions and retains the baseline checkpoint if
fine-tuning fails to improve it. No deployment replacement is automatic.

The first completed refinement epoch reduced development CER 7.9948% →
7.7692%, WER 24.9188% → 24.5401%, and exact lines 50 → 53/574. It reduced
90 character errors. Paired error counts improved on 183 lines, worsened on
143 and were equal on 248. Digit-containing line CER changed 9.5126% →
9.4047%. These are preliminary validation results; the 21-document bootstrap
interval for the CER reduction includes zero at its lower bound, and the
candidate is selected on this same validation set. Do not present the small
initial change as an independent statistically established improvement.

`watch_refinement.py` refreshes the local report per completed epoch and runs
the paired validation comparison after normal completion. It records failure
or interruption without evaluating test, replacing the web model, or sending
messages. The run's `result.json` is the completion signal.

Artifacts: `E:/AI_thucchien/Baitaplon/ocr-paper-followup-20261105/`:

- `UIT-HWDB-2211.05407.pdf`, rendered pages 4 and 6, `paper-text.txt`;
- `legacy_single_val.json`, `padding_probe.json`, `baseline_error_strata.json`;
- `masked-refine/` for provenance, source snapshots, baseline comparisons,
  epoch predictions and selected weights;
- `refine.stdout.log` and `refine.stderr.log` for progress/failure evidence.

## Model direction after the correctness repair

Targeted visual review also confirmed a reference issue in validation image
`train_data/88/18.jpg`: the image reads `bên ngút ngàn Trường Sơn.` while its
reference inserts `rừng núi`. The image was viewed at original resolution;
this is recorded in `visual_label_issue.json` and the contact sheet
`difficult_validation_examples.png`. Only three difficult examples were
inspected for this check; it is not an exhaustive transcription audit.
The locked evaluation references are not edited during this ablation, and
the single label issue is not presented as the cause of all recognition error.

The paper's results support evaluating a deeper visual handwriting encoder
and richer learned context. They do not prove that simply enlarging this
network will beat the current baseline. The decision order here is:

1. Establish an image-only, padding-invariant baseline and measure refinement.
2. Keep error strata for digits, marks, space boundaries and difficult source
   documents; compare candidate changes line by line, not just average loss.
3. For an architectural experiment, add residual visual depth and/or a masked
   attention encoder trained end to end on image features, retaining CTC as
   the first controlled output head. Alternatively reproduce the handwriting
   BiCRNN more closely. Do not label an adaptation as an exact paper reproduction.
4. Test mild geometry/stroke augmentation and balanced numerical examples as
   separate ablations based on training data. Do not adopt transformations
   merely because the paper compares stroke-width versions.
5. Reserve new independent handwriting images/writers for a final generalization
   check if development is repeatedly tuned. Current validation gains remain
   development comparisons, even with document-group bootstrap intervals.

This review does not claim a completed TransformerOCR implementation or a
new state-of-the-art score. The implemented candidate is the controlled
normalization repair and visual-only fine-tuning described above.
