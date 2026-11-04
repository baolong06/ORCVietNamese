# Reproducible SVTR continuation experiment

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
