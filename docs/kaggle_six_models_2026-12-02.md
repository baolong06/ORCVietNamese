# Six-model Kaggle T4 training plan and execution record

The latest user instruction is authoritative: while the configured Claude API
has no quota, run two image-only OCR models first. When genuine train-only
teacher contexts are complete, prioritize HTR-ConvText at the next available
GPU/checkpoint-session boundary. Do not leave both GPUs idle waiting for an API.

## Hardware and data verified

The private probe `bolong0916/ocr-six-t4-probe` completed successfully:
Python 3.13.16, Paddle GPU 3.2.2, CUDA 12.6 runtime, and two Tesla T4 GPUs with
15,360 MiB each. A GPU matrix multiplication succeeded on each device. This
confirms compatibility; it does not establish end-to-end OCR speedup.

The complete 119,162-image word/line/paragraph snapshot and shared source-group
splits are preserved. See [full corpus protocol](full_corpus_training_2026-12-02.md).
Data are uploaded privately to `bolong0916/uit-hwdb-ocr-packed-20261202`; source
and portable manifests are in private `bolong0916/ocr-six-training-assets`.
Kaggle automatically expands ZIP inputs. Binary-suffixed image archives avoid
uncontrolled expansion of 119,162 image files during dataset ingestion.

The local suite remains active until actual cloud training has been verified.
Its checkpoints are kept as historical artifacts, and are not silently treated
as a cloud run or mixed with a new randomly initialized experiment.

## Models and comparison boundary

Five visual-only models: ContextHTR, CNN–BiLSTM–CTC, CNN–BiGRU–CTC,
CNN–TCN–CTC and CNN–Transformer–CTC. The first two receive GPU 0 and GPU 1,
respectively. Each child sees only its assigned physical GPU through
`CUDA_VISIBLE_DEVICES`, and uses logical `gpu:0` internally.

The sixth, `htr_convtext_v1`, is a project-defined experimental architecture,
not a claimed reproduction of a published model with that name. It adds a
384-dimensional context prediction branch and gated context fusion to the
CNN–TCN recognizer. The branch predicts context from pooled visual features.
It never takes a reference transcript or LLM context as input to recognition.

During training only, the configured Claude API creates short topic descriptions
from text in the train partition (185 source documents). A pinned local MiniLM
encoder embeds the descriptions to normalized 384-dimensional target vectors.
The image branch learns those targets via an auxiliary cosine loss weighted
0.05, together with normal CTC transcription loss. For paragraphs, all detected
image lines receive the document context target. Heldout labels, images, previews
and image paths do not enter teacher API requests. There are no API calls inside
the GPU step loop. All original OCR labels remain unchanged.

This is **LLM-assisted supervision**, so ConvText must be marked separately from
the five no-LLM baselines in every table. Inference remains image-only and does
not call an LLM. Teacher cache model, source manifest and vector hashes are
recorded. A missing, incomplete or mismatched cache blocks ConvText, while
visual-only jobs remain eligible. No heuristic cache is passed off as generated
by the LLM.

The existing `llm=false` field refers to API/postprocessing inside the visual
runtime; it must not be interpreted as absence of teacher supervision. ConvText
records `llm_context_distillation=true`, `llm_used_for_training_targets=true`,
and `llm_required_at_inference=false` explicitly.

## Quota and session handling

The configured gateway returned HTTP 429 `Token quota exceeded`, with a reported
reset delay. The local teacher builder waits/retries and caches successful
document contexts. API keys stay in the ignored backend `.env`; no key is
written to notebook code, uploaded dataset, notebook output or source archive.

Cloud sessions train two independent models concurrently and checkpoint at full
epoch boundaries after an approximately one-hour worker budget. Every model
retains the full 5-word + 60-joint epoch budget; session checkpoints do not imply
training completion. Optimizer/AMP state and progress are preserved. The private
checkpoint dataset enables continuation across Kaggle session limits. Session
resumption uses stable paths and fixed training arguments.

HTR-ConvText is prioritized as soon as its complete teacher cache is attached
to a continuation session. A running Kaggle dataset mount cannot be replaced
mid-step, so the controller attaches the updated private dataset at a session
boundary. This avoids discarding a currently running epoch merely because the
API became available.

The controller saves outputs locally before creating a continuation version.
Every finished model is evaluated separately on word, line and paragraph test
data only after checkpoint selection. Training-only completion is distinguished
from completion of all six models' evaluations.

The account quota API initially reported 21,600 GPU seconds (six hours), then
108,000 seconds (30 hours) on a subsequent live read, with reset on 2026-12-05.
The capacity probe consumed some quota. Treat this as dynamic account state,
not a fixed guarantee. Completed-epoch continuation is required across session
and quota limits. No paid quota expansion is authorized or performed.

## Current verification limits

Local tests verify that the context predictor receives finite gradients and
that inference needs only image features; test/validation paths cannot enter
the auxiliary context loss. Scheduler tests confirm that missing teacher data
selects ContextHTR and BiLSTM, and ready teacher data prioritizes ConvText.

The T4 probe is a completed cloud hardware check. Submitted/queued/bootstrap
notebooks are not evidence that two models are already learning. The execution
record must report `MODEL_STARTED` and subsequent worker loss/progress before
claiming actual parallel cloud training.

The API recovered during setup. All 185 train-document context descriptions
were generated by `claude-sonnet-4-6`, encoded to a normalized `(185, 384)`
array, checksum-verified, and uploaded privately. Contexts SHA-256:
`0c254750c7213b76c5b69bc9d3d0252bae1402867f36b52408faec522e5df4d9`;
vectors SHA-256:
`6d520e34cf0b11c19675af3cab764252883f6c600a77101ff7ff3bc041ec3030`.
Teacher inputs came only from the locked paragraph train manifest. Some gateway
JSON responses were incomplete/contained trailing commentary; successful
documents were cached and missing batches retried, without substituting outputs.

The first data-import attempt failed because an image ZIP dataset was expanded
by Kaggle and the expected portable manifest was absent in that dataset. That
failed run was not counted as training. The corrected entrypoint also locates
the manifest in the private source-assets dataset, whose server-side file list
was verified before the revised run. The dual-T4 hardware probe remains the
only completed cloud verification until worker loss logs are present.

## First real dual-T4 session and output recovery

Both visual workers were verified learning on separate GPUs before the local
suite was stopped. Their first cloud session ended with exit code 75 after full
epoch checkpoints, not a numerical/model failure:

| Model | Word epochs completed | Joint epochs completed | Val word CER | Val line CER | Val paragraph CER |
|---|---:|---:|---:|---:|---:|
| ContextHTR | 5 | 4 | 17.1442% | 8.7767% | 15.3291% |
| CNN–BiLSTM–CTC | 5 | 5 | 24.2113% | 11.4659% | 19.3250% |

These are incomplete-run validation results, not final model/test comparisons.
The cloud runs started from random weights; the more advanced local ContextHTR
checkpoint is preserved separately and is not substituted for a cloud result.

Kaggle exposed a single `_output_.zip` instead of individual `state.zip` and
status files. The original manager's filename filter skipped that wrapper and
marked the session as needing repair, interrupting automatic continuation.
At the progress audit this was identified; the 2,304,802,887-byte output wrapper
was downloaded and selectively unpacked. It contained a 177,948,792-byte state
archive and all 13 frozen training source files. The source hashes matched both
saved model provenances exactly, and the complete-epoch optimizer checkpoints
were present. No completed training epochs were reported lost.

`output_recovery.py` now handles both individual outputs and the wrapped format,
rejects unsafe archive paths, and does not expand the image dataset again.
Recovery tests cover the wrapper and partial downloads. The manager can resume
from a verified local output folder. The next kernel also removes temporary
image/input copies only after workers checkpoint, reducing output size. These
are orchestration changes; model/loss/data/training settings stay frozen.
