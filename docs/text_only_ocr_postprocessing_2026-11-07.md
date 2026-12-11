# Text-only embedding and LLM selection after OCR

The goal is faithful Vietnamese transcription. The LLM API must never receive
the uploaded image, any crop or preview, image bytes, or an image file path.
This replaces the image-assisted design from 2026-11-06. It does not translate
to another language or replace written words with fluent synonyms.

## Data flow

1. The local HTR checkpoint produces greedy CTC text and up to five CTC beam
   hypotheses from character probabilities. The image is used only by OCR.
2. A local multilingual MiniLM ONNX encoder embeds OCR text, hypotheses and
   retrieved training contexts into normalized 384-dimensional vectors.
   Retrieval uses cosine >= 0.68 plus lexical overlap, with at most three
   contexts per line. Validation/test labels are not retrieval inputs.
3. Backend cosine scores compare each candidate with the original OCR and
   with its closest retrieved context. CTC log probabilities are retained
   when available. Similarity is semantic evidence, never OCR confidence.
   An optional train-only trigram scorer adds language log likelihood and OOV
   ratio to these same candidates. It is disabled by default; see the
   [2026-12-01 research and pilot](ngram_ocr_research_2026-12-01.md).
4. The LLM receives plain text: line IDs, original OCR, candidate IDs and text,
   the CTC/cosine scores, and bounded reference contexts. Raw embedding arrays
   stay local; the LLM uses their computed similarity scores and readable text.
5. The API returns exactly one candidate ID for each line and uncertain spans.
   The backend reconstructs the output from its own candidate table in the
   original line order. It rejects unknown, duplicate, missing or cross-line
   choices, free-text rewrites, incomplete replies, and excessive edits.
6. Original OCR remains in `results`. Accepted selection, changes, uncertainty,
   timing and diagnostics remain in `llm`; the web UI shows one final result.

`correct_ocr(results, enabled)` has no image parameter. The module imports no
image decoder/encoder. Anthropic Messages, OpenAI-compatible Chat Completions,
and Mistral Chat payloads contain text only. There are no file attachments, image
URLs, image tools, image verification calls, redirects or hidden retries.
Only selected text/score fields are copied from OCR rows and contexts; preview,
path and arbitrary metadata fields are omitted. At most one LLM request is made.

The API key stays in the backend. A model that supports vision can still be
used, but receives only text. There is no environment switch to reenable images.
The LLM health and result objects state `input_mode: text_only` and
`images_sent: false`, including disabled/error outcomes.

## Failure handling and limits

Missing/corrupt embedding assets fall back to OCR text candidates without
semantic scores. Missing API configuration, HTTP/network errors, malformed
responses or invalid selections preserve original OCR. The candidate list is
bounded to the original plus five alternatives per line; input is capped at
4,000 characters and 32 lines. The existing global edit budget still applies.

Cosine can rate synonyms highly even when they are different written words.
Therefore the highest cosine does not automatically win. The LLM considers
grammar, context and CTC scores, and is instructed to keep the original when
uncertain. Candidate-only selection prevents arbitrary generated words; it
does not prove that the selected candidate matches the paper. If the correct
reading is absent from OCR hypotheses, this layer cannot recover it.

The OCR checkpoint, training procedure and raw-model benchmark are unchanged.
The old six-line image-assisted smoke results are historical and cannot be
used as evidence of accuracy for this text-only version. A separate comparison
with raw OCR on a disjoint labeled set is needed before claiming better CER/WER.

## Verification

Offline tests cover text-only request bodies for both providers, projection of
preview/path/extra metadata, rejection of free text and unsupported number
changes, valid CTC corrections, multi-line ordering and invalid IDs, uncertainty,
HTTP failure fallback and CTC decoding. Semantic tests cover train-only index
validation, checksums, lexical filtering and candidate-to-context cosine scores.
The server adapter test asserts that correction receives only OCR rows and the
enable flag. Frontend TypeScript/build checks preserve the single-result UI.

On 2026-11-07, all 26 backend tests and four CTC candidate tests passed, as did
the frontend production build. The real local encoder loaded 5,102 normalized
384-dimensional index vectors. One live text-only API request using saved OCR
output from the user's earlier sample selected `khắc phục tình trạng...` from
CTC alternatives to the original `khắc phục trình trạng...`. The audited request
had two text messages, zero image blocks and zero attachments. No training
context passed retrieval filtering for that sample, so this is a successful
candidate-selection integration check, not evidence of retrieval accuracy gains.
The text-only report is [saved here](text_only_ocr_validation_2026-11-07.json).
The restarted local backend also reported text-only LLM input in `/healthz`.
