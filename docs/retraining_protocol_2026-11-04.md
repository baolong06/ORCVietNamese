# UIT-HWDB line retraining protocol (2026-11-04)

## Goal

Improve line-level Vietnamese handwriting recognition over the deployed SVTR Stage 2 checkpoint, measured by character error rate (CER) and word error rate (WER) on the same data and normalization. A high confidence score on one image is not evidence of correct transcription.

## Sources and scope

- The current input is `C:\Users\LuongBaoLong\Downloads\UIT_HWDB_dataset_v2_audit`, an audited copy of UIT-HWDB with word, line, and paragraph crops. These are three views of the same source documents, not three independent corpora.
- The Colab notebook `Vietnamese_Handwriting_OCR_UIT_HWDB.ipynb` outlines CNN–BiLSTM–CTC, NFC label normalization, source-group validation, and test isolation. Its training/result cells do not contain completed model results.
- The UIT-HWDB paper describes synthetic offline images transferred from online handwriting; deployment on phone photos remains a separate domain-shift question: https://arxiv.org/abs/2211.05407
- SVTR uses local and global visual mixing for text recognition: https://ijcai.org/proceedings/2022/124
- TrOCR is a possible pretrained encoder-decoder comparison, not an evaluated replacement here: https://arxiv.org/abs/2109.10282

## Current data snapshot

The local manifests are in `E:\AI_thucchien\Baitaplon\ocr-retrain-20261103`. They were generated from the current audited line `label.json` files and JPEGs, not from the older deleted V2 CSVs. The official test partition was preserved. Document transcripts were normalized for grouping by case folding and removing non-alphanumeric characters. Exact and near-matching document transcripts (RapidFuzz ratio >= 90 with length-ratio >= 0.8) were grouped; image SHA-256 collisions were also grouped. Training documents sharing a group with test were excluded. Ten percent of the remaining groups were assigned to validation using seed 2026. Image labels were NFC-normalized and left otherwise intact.

| Partition                          | Line images | Word images from corresponding source groups |
| ---------------------------------- | ----------: | -------------------------------------------: |
| Train                              |       5,475 |                                       83,612 |
| Validation                         |         574 |                                        9,111 |
| Original test                      |         201 |                                        2,881 |
| Excluded for test-document overlap |       1,023 |                                       15,139 |

All 7,273 current line images have labels and exist on disk. No clean-split group or exact image SHA-256 crosses partitions. The dictionary covers every character in the line labels. At input height 48, 672 train and 70 validation lines have a natural proportional width above 800 pixels, so the current 48 x 800 resize compresses them. The maximum label length is 125; 49 labels exceed the old `max_text_length: 100`. At 200 CTC steps, none of the 7,273 line labels fails the simple minimum-step condition. These counts establish data structure, not transcription accuracy.

## Experimental gate

1. Record the existing checkpoint's line validation CER, WER, exact match, inference time, and errors by width and accented characters.
2. Fine-tune using only `train.tsv`, selecting checkpoint and settings by `val.tsv`. Preserve the original checkpoint and every run's config, manifest hashes, logs, seed, and weights.
3. Use UIT-HWDB-line only for this run. Word and paragraph crops are excluded from training.
4. Evaluate the original test once after selecting the final configuration. The existing checkpoint was previously trained on the original training split, which contains documents matching the original test. It may also have seen the new validation documents. Therefore fine-tuning from it cannot yield a clean held-out generalization claim even after filtering the new training manifest. A fresh training run or a verifiably disjoint pretrained checkpoint is required for that claim.
5. Replace the web demo model only after a comparable validation improvement and a working end-to-end inference test. Keep old weights for rollback. Report runtime and failure cases alongside CER/WER.

The image `test_data/251/13.jpg` shown in the demo has reference `đổi mới phương thức lãnh đạo của cấp ủy Đảng theo phương châm`; the deployed SVTR returned `đải mới phương thức lãnh đẹc của cấp ủy Đảng theo nhương châm`, giving CER 6.56% and WER 23.08% for that single sample. It is a viewed test example and must not guide model selection.
