# Reproducible SVTR continuation experiment

## New OCR-only run from the project dataset

The 2026-11-04 retraining request is implemented separately in
`prepare_htr.py`, `train_htr.py`, `eval_htr.py` and `infer_htr.py`. See
[`docs/retraining_ocr_only_2026-11-04.md`](../docs/retraining_ocr_only_2026-11-04.md)
for papers, the word-to-line curriculum, split boundaries and evaluation rules.
The compact CNN–BiLSTM–CTC starts from random weights and uses greedy decoding;
it imports no web LLM code. Artifacts and progress are under
`E:/AI_thucchien/Baitaplon/ocr-training-20261104-v2`.

The sections below describe the earlier SVTR continuation experiment and must
not be used as metrics for this new model.

The 2026-11-05 follow-up repairs padding-sensitive GroupNorm and reference-based
batch grouping. New runs default to `--padding-mode masked`; old checkpoint
provenance without that field loads legacy normalization and evaluates at batch
1 by default. `refine_htr.py` makes a separate validation-only fine-tuning run
from the previous fresh checkpoint. See
[`docs/uit_hwdb_paper_followup_2026-11-05.md`](../docs/uit_hwdb_paper_followup_2026-11-05.md)
for the paper review, actual repairs, and limits of comparison with Table IV.

The next architectural experiment is `context_htr.py` + `train_context_htr.py`:
two residual visual blocks and two masked self-attention blocks warm-started
from the validated masked HTR checkpoint, with greedy CTC. New branches begin
as identity mappings. See
[`docs/context_ocr_experiment_2026-11-05.md`](../docs/context_ocr_experiment_2026-11-05.md).
The active artifact directory is `E:/AI_thucchien/Baitaplon/ocr-context-20261105/context-v1`.

The user's subsequent request for full training of that architecture from
random weights is implemented in `train_context_scratch.py`. Its complete
word/line schedule, atomic optimizer/AMP checkpoints, and evaluation contract
are documented in
[`docs/context_from_scratch_2026-11-05.md`](../docs/context_from_scratch_2026-11-05.md).
The new run is `E:/AI_thucchien/Baitaplon/ocr-context-from-scratch-20261105/run-01`;
it loads no preceding model on its initial launch. Prior `context-v1` and
`augmentation-v1` artifacts describe warm-start experiments, not this run.

This experiment measures whether the existing SVTR Stage2 model benefits from the corrected current UIT-HWDB line labels. It uses PaddleOCR release/2.7 source and a separate Paddle GPU environment. It does not change the web environment.

The current data snapshot is `E:/AI_thucchien/Baitaplon/ocr-retrain-20261103`. Headerless UTF-8 TSV rows are `absolute_image_path<TAB>NFC_text`. The coordinator regenerated them from the current audited images/JSON labels, preserved official test, grouped document transcripts with similarity >=90, removed training documents connected to test, and reserved about 10% of remaining groups for development using seed 2026. Exact image SHA256 and document groups are disjoint. Counts: train 5,475; development 574; official test 201; excluded historical training rows 1,023. The directory also contains portable CSVs and `summary.json` with provenance. No test rows participate in optimizer updates or checkpoint selection.

The split can be recreated with `training/prepare_manifests.py --line-root <path-to-UIT_HWDB_line> --output <new-empty-directory>`. A fresh run on the 2026-11-04 audited input reproduced the three TSV SHA-256 hashes recorded in `summary.json` exactly. It does not edit the source dataset.

These development/test splits are **not unseen relative to initialization**: the downloaded historical SVTR checkpoint was trained on original UIT-HWDB training documents, including the newly carved development documents and documents whose text overlaps official test. Scores here are development comparisons. An independent generalization claim requires a fresh model or a demonstrably disjoint pretrained model and a locked evaluation corpus.

This experiment uses UIT-HWDB-line only. Word and paragraph crops are outside the training manifests; no word crop is fed to the optimizer.

The model dictionary has 161 lines including a space. Historical Paddle decoding adds another space and a CTC blank, and the actual checkpoint head contains 163 classes. The trainer preserves that exact mapping for compatibility; it does not silently rebuild the head. Labels up to 125 characters are accepted rather than the original 100-character cutoff. Every target is checked for OOV and CTC time-step feasibility (T=200 including repeated labels).

Preprocessing follows PaddleOCR's fixed-width `resize_norm_img`: BGR, height48, aspect ratio preserved until width800, normalized to [-1,1], zero padding. Geometric transformations and random erasing are omitted to preserve Vietnamese accent marks; training uses mild brightness/offset variation. A separate `--crop-band` ablation measures vertical whitespace cropping. Its score must improve before it is deployed.

The full continuation uses AdamW LR1e-5, weight_decay0.01, global norm clip5, batch4 with two gradient accumulation steps, seed2026, at most three epochs, and early stopping after two epochs without lower development corpus CER. Every epoch saves predictions, corpus CER/WER and exact match. Only an epoch strictly below baseline CER creates `best_cer.pdparams`. `latest` is a training snapshot, not a deployment recommendation.

Example PowerShell command (from repository root):

```powershell
$env:PYTHONUTF8='1'
E:/AI_thucchien/Baitaplon/ocr-train-env/Scripts/python.exe training/train_svtr.py `
  --paddleocr E:/AI_thucchien/Baitaplon/PaddleOCR-demo `
  --config rec_svtr_stage2.yml --dict vietnamses_dict.txt `
  --checkpoint E:/AI_thucchien/Baitaplon/svtr-demo/SVTR/Stage2/best_accuracy/best_accuracy `
  --train E:/AI_thucchien/Baitaplon/ocr-retrain-20261103/train.tsv `
  --val E:/AI_thucchien/Baitaplon/ocr-retrain-20261103/val.tsv `
  --output E:/AI_thucchien/Baitaplon/ocr-retrain-20261103/svtr-full `
  --epochs 3 --batch-size 4 --accumulate 2 --eval-batch-size 8
```

Use `--eval-only` with an explicit manifest for evaluation. The CLI reads no test file implicitly. Manifest/checkpoint hashes and parameters are recorded in `provenance.json`.

Primary references: [SVTR paper](https://ijcai.org/proceedings/2022/124), [UIT-HWDB paper](https://arxiv.org/abs/2211.05407), [PaddleOCR recognition training](https://paddlepaddle.github.io/PaddleOCR/v2.10.0/en/ppocr/model_train/recognition.html). These motivate visual local/global mixing and explicit CTC sequence training; improvement on this corpus is established by measurement, not inferred from architecture.

The 2026-11-04 line-only diagnostic run uses `--freeze-backbone --safe-crop-band --lr 0.000005 --amp`. The backbone stays in evaluation mode while its parameters are frozen. The safe crop removes broad vertical margins only when it retains at least 98% of detected ink. The original checkpoint scored CER 0.0332573 and WER 0.1140446 on the 574-line development set with that preprocessing; any new checkpoint must beat this matched baseline.

## SVTR web decoder

The web demo now uses a CTC prefix beam decoder with character trigram and word bigram scores built **only from `train.tsv`**. Build its portable counts with:

```powershell
python training/build_decoder_lm.py --train E:/AI_thucchien/Baitaplon/ocr-retrain-20261103/train.tsv --output viz/backend/decoder_lm.json
```

The artifact records the training manifest SHA-256 and has no image paths or validation/test labels. The decoder parameters were selected on a 120-line development subset (seed 2026) and then checked on the remaining 454 lines. On all 574 development lines, the deployed SVTR checkpoint with the same safe crop went from 1,327 to 1,047 character errors, 1,054 to 739 word errors, and 174 to 243 exact lines. That is CER 3.3257% to 2.6240% and WER 11.4045% to 7.9961%. These are development comparisons, not an independent held-out generalization result because the historical checkpoint may have seen the new validation documents. The web decoder keeps the original SVTR weights. It does not report the greedy path's confidence as the beam text's confidence.

Character errors decreased for 20 of the 21 validation documents and increased by five characters for one document. The two viewed test examples `test_data/251/12.jpg` and `13.jpg` were checked after selecting the decoder parameters; both match their references with the default preprocessing off. They were not used to choose the decoder parameters or weights.

Set `PADDLEOCR_PYTHON` to the Python interpreter containing PaddleOCR/Paddle when the web server runs in a separate environment. Set `SVTR_DECODER=greedy` to compare with the former decoder without changing weights. Both image preprocessing and decoder settings must match when comparing results.
