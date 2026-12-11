# Embedding-assisted, image-grounded OCR postprocessing

> Historical design and development results from 2026-11-06. The image-input
> steps below were removed on 2026-11-07 at the user's request. The current
> implementation sends only text and uses strict OCR candidate selection; see
> [the current design](text_only_ocr_postprocessing_2026-11-07.md). These earlier
> image-assisted measurements do not evaluate the current text-only pipeline.

## Objective

Improve the demo's final transcription using real sentence embeddings and
visual OCR alternatives, while preserving the user's single-result UI.
The target is faithful transcription, not paraphrasing into a more plausible
sentence. Semantic similarity alone cannot establish which letters appear
in an image: synonyms may have high cosine scores while being the wrong words.

## Implementation

1. The epoch-58 HTR checkpoint still produces its original greedy CTC output.
   `ctc_candidates.py` also exposes up to five prefix-beam hypotheses, scored
   only by character probabilities. No lexicon/LM score is added, and the
   model's weights or published OCR metrics do not change.
2. A pinned multilingual MiniLM sentence embedding model runs locally through
   ONNX Runtime CPU. Tokenization is capped at 128 tokens. Mean pooling excludes
   attention padding and the final 384-dimensional vectors are L2-normalized.
3. The index contains 5,102 unique lines from the locked 5,475-line training
   manifest. Its source SHA-256, model revision and vector-file hash are saved.
   Validation/test references and uploaded images are not added to the index.
4. Cosine similarity retrieves up to three training contexts only above 0.68
   and with lexical overlap. A close topic alone is not accepted as spelling
   evidence. Candidate-to-OCR cosine scores are included as semantic consistency
   hints, explicitly distinct from OCR correctness/confidence.
5. The vision LLM receives the original image, greedy text, visual hypotheses
   and bounded reference contexts as JSON data. Prompts prohibit synonym
   rewrites, unsupported sentence completion, changes to names/numbers/negation
   based only on context, and following instructions inside the data.
6. A valid complete JSON reply and the original change-budget guard are still
   required. For risky local changes not supported by CTC, one additional
   image-reading request receives the original image/OCR without the proposed
   text, embedding candidates or retrieved contexts. It must agree with the
   proposal after case/punctuation/whitespace canonicalization. Otherwise the
   original OCR is retained. There are at most two vision calls per correction.
7. Missing/corrupt embedding assets fall back to image + OCR alternatives.
   Missing vision API config or vision errors preserve raw OCR as before.
   Retrieval/index details are API diagnostics; the frontend stays unchanged.

The second image read uses the same model/provider with a different prompt;
it is not an independent human verification and can reproduce the same mistake.
In particular, no embedding score proves that a synonym is written in the image.

## Why this embedding model

The [model card](https://huggingface.co/sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2)
documents multilingual 384-dimensional sentence embeddings and masked mean
pooling. [Sentence Transformers](https://sbert.net/docs/sentence_transformer/usage/semantic_textual_similarity.html)
documents cosine similarity for semantic comparison. This model is used only
for web postprocessing; no LLM or embeddings are added to OCR training.

The configured Mode API model list currently exposes chat models rather than
an embedding model, so embeddings are local and need no additional API key.
Pretrained model assets are distributed with their model card and Apache 2.0
license; weights, tokenizer and vector array use Git LFS. No key enters Git.

## Verification and limits

Unit tests cover CTC blank/repeat alignment sums, visual alternatives without
language scores, train-only index validation, checksum corruption, lexical
filtering, prompt data separation, synonym/number rejection and confirmation
of genuinely large local OCR errors by a second image read.

The initial strict lexical guard rejected valid corrections on two of six
development images. It was replaced by the bounded image reread described
above, with a regression test. That failure is preserved in the local initial
comparison artifact; it is not presented as a successful improvement.

On the user's screenshot crop, greedy OCR read `trình trạng`; its visual CTC
alternatives included `tình trạng`, and the final model chose the latter.
No training context passed the retrieval threshold for that example. Therefore
the example demonstrates image/CTC candidate selection, not an isolated
accuracy gain caused by retrieval or embedding alone.

A fixed six-line development smoke comparison (seed 20261106) is recorded
locally before/after the change. Labels are used only for scoring after the
LLM replies, not passed into prompts. The sample is too small and reused
during debugging; it cannot establish general CER/WER gains or independent
generalization. The official OCR benchmark remains the raw-model result.

After the image-reread change, this six-line check had 24 raw OCR character
errors, 3 after the previous image+OCR LLM, and 3 after the new pipeline.
Two valid large corrections needed the image reread and were confirmed.
This preserves the old pipeline's quality on the tiny check, but provides no
evidence of a general accuracy improvement from embeddings. Nondeterminism
and sample reuse further limit interpretation. Wider evaluation is needed.

Local diagnostic files are under `E:/AI_thucchien/Baitaplon/`:
`embedding-user-sample-20261106.json`, `semantic-llm-checks-20261106.json`
and `semantic-llm-final-checks-20261106.json`. They are not published as a new
benchmark or used to modify the OCR checkpoint.
