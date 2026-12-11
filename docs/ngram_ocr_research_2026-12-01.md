# N-gram evidence for text-only OCR selection

## Material reviewed

- User video: [N-gram Language Modeling | Theory, Math, Code](https://www.youtube.com/watch?v=Vc2C1NZkH0E), Learn With Yash Agrawal, 2021-01-01.
- [Author's notebook and slides](https://github.com/yashbuild/Learn-With-Yash-Agrawal/tree/main/General_NLP/N-gram_Language_Modeling).
- [NLTK language models](https://www.nltk.org/api/nltk.lm.html) and [Witten-Bell smoothing implementation](https://www.nltk.org/_modules/nltk/lm/smoothing.html).
- [Jurafsky and Martin, N-gram Language Models](https://web.stanford.edu/~jurafsky/slp3/3.pdf).
- [Hannun, Sequence Modeling with CTC](https://distill.pub/2017/ctc/), for the distinction between visual probabilities and language priors.

The video's auto-generated English transcript was exported and read, together
with the original notebook. The video explains counting consecutive tokens,
estimating next-token probabilities from the previous two tokens, ranking
continuations, and the zero-count problem. Its notebook uses the English Brown
corpus, direct trigram/bigram ratios, and next-word generation. It does not
implement OCR, embeddings, a Transformer LLM, or smoothing. Smoothing is named
as further work near the end. Auto-transcription calls some trigrams bigrams;
the notebook's numerator and two-token context clarify the intended order.

## Adaptation to this project

The new component scores complete OCR candidates, without predicting new words.
The existing `ctc_beam.py` and `build_decoder_lm.py` contain a legacy SVTR
decoder LM, but that decoder is not used by the deployed ContextHTR pipeline.
This change leaves raw greedy CTC and the visual candidate beam unchanged.

Three evidence types remain separate:

1. CTC: compatibility of a transcription with OCR character probabilities.
2. N-gram: how common short sequences are in training text.
3. Embedding: semantic similarity to OCR text and retrieved training contexts.

Claude receives these scores with the same fixed candidate IDs. A high language
score cannot authorize a synonym, inserted word, changed name/number/negation,
or a new transcription. The only accepted output is an existing candidate ID.
No image bytes, previews, paths, or image-verification request are added.

## Statistical model

Training uses only locked `train.tsv`, SHA-256
`0de3b726780cf6b6dce41996c543ad3372d853f3f2f4673b09f0c0d2759d2b73`.
The builder checks both this hash and `htr_summary.json`. It refuses an existing
output. The loader checks the artifact checksum, split, tokenization, order and
the same pinned training hash. Validation/test labels are excluded from fitting.

Tokens are NFC/casefold space-delimited Vietnamese syllables and punctuation;
they are not claimed to be linguistically segmented Vietnamese words. Boundaries
reset at each training line; no n-grams are counted across unrelated lines.
Tokens seen only once map to `<unk>`. Prediction categories include end-of-line
and `<unk>`, but not the start marker. A Lidstone unigram with alpha 0.1 gives
positive mass to all categories. Higher orders use Witten-Bell interpolation:

`P(w | h) = C(h,w)/(N(h)+T(h)) + T(h)/(N(h)+T(h)) * P(w | shorter(h))`

An unseen history backs off. Sentence score is the sum of natural log
probabilities, including end-of-line; the mean divides by the scored token count.
The API gets both, plus token count and OOV ratio. These are not calibrated OCR
confidence or an LLM's token likelihood. Raw text is not lowercased or modified
in the candidate table. Average score is evidence, not an automatic ranking rule.

The artifact has 5,475 training rows, 2,266 prediction categories and checksum
`4f5058837d6d05b748ff20858f370f7e261356abf16aac6888d59044bee68b4c`.

## Fixed pilot protocol

Before API comparison: choose 32 validation indices with Python
`random.Random(20261201).sample(range(574), 32)`. Use epoch 58 and its pinned
checkpoint. Generate each line individually with image-only geometry and no
reference-dependent input. Save the unchanged greedy text plus five visual
beam alternatives. No official-test images are used.

Diagnostics on these 32 lines: greedy, visual beam top-1, n-gram-only top score,
and a reference-selected candidate oracle. The last two are diagnostics and
will not be deployed as transcription policies. The oracle is only an optimistic
bound within this candidate list, not an achievable model result.

API pilot: the first eight indices in that already-random sample; same OCR
rows/candidates, local embeddings, Claude model and prompt in both conditions.
Run without n-gram fields, then with them, two requests concurrently, at most
60 seconds per request for the experiment. References never enter API prompts.
Count API failures, CER, WER, exact lines, improvements and regressions. A failed
request uses original OCR as the effective result. Keep punctuation/spacing in
metrics. Do not tune parameters on the pilot. It is a small exploratory sample
of the previously used validation set and cannot establish general improvement.

Default `OCR_NGRAM_ENABLED=0` keeps this experimental evidence opt-in. A neutral
or worse pilot is insufficient to promote it to the default demo path. No image
OCR training or previously reported raw-model CER/WER is changed by this work.

## Reproduce

```powershell
.venv/Scripts/python.exe training/build_ocr_ngram.py --train C:/OCR/data/train.tsv --output models/ocr-ngram/language_model.json

# Paddle GPU environment; writes a new cache outside the repository.
python training/collect_ocr_candidates.py --run models/context-htr-epoch58 --manifest C:/OCR/data/val.tsv --count 32 --seed 20261201 --output C:/OCR/ngram-val-candidates.json

# Backend environment; --live makes 16 text-only API requests in total.
.venv/Scripts/python.exe training/eval_ocr_ngram.py --candidates C:/OCR/ngram-val-candidates.json --live --api-samples 8 --output docs/ngram_ocr_validation_2026-12-01.json
```

The supplied artifact may be used directly; the builder intentionally refuses
to overwrite it. To rebuild for comparison, select a new output filename.

## Results

The fixed pilot completed. [Full results and eight paired API cases](ngram_ocr_validation_2026-12-01.json).

| Selection on 32 validation lines | Character errors | CER | WER |
| --- | ---: | ---: | ---: |
| Greedy OCR | 109 | 5.2632% | 17.9916% |
| Visual beam top-1 | 109 | 5.2632% | 17.9916% |
| N-gram score alone (diagnostic) | 116 | 5.6012% | 18.8285% |
| Reference-selected candidate oracle (unattainable diagnostic) | 94 | 4.5389% | 15.4812% |

| Paired Claude pilot on the same 8 lines | Character errors | CER | WER |
| --- | ---: | ---: | ---: |
| OCR | 20 | 4.3197% | 18.6916% |
| Claude without n-gram evidence | 20 | 4.3197% | 18.6916% |
| Claude with n-gram evidence | 19 | 4.1037% | 17.7570% |

All 16 requests completed with valid selections. One line improved by one
character (`lặng kẽ` -> `lặng lẽ`), seven retained the same error count, and no
line worsened relative to the baseline within these eight. Neither condition
produced a fully exact line. Request latency medians were 8.15 seconds without
and 11.94 seconds with n-gram fields; maxima were 19.86 and 53.23 seconds. This
single ordered run cannot separate provider latency/load or sampling variation
from the effect of extra fields. Claude sampling was not controlled, and there
are no repetitions or confidence intervals.

Decision: retain the experimental flag **off by default**. One character is
insufficient evidence for promoting this feature, while the n-gram-only result
shows why a language prior must not dominate visual evidence. The candidate
oracle shows a second limit: even an ideal selector among these alternatives
cannot remove the remaining 94 errors on the 32-line sample. Candidate coverage
should be measured and improved before expanding LLM freedom. More paraphrasing
would not repair that limitation faithfully.

35 backend tests passed, including normalized conditional distributions, finite
scores on unseen text, Unicode and sentence boundaries, train provenance and
checksum rejection, unchanged candidate order/text, missing-model fallback and
text-only API projection. The frontend production build passed. A stale method
description claiming that LLM compared images was corrected to describe the
actual text-only selector. The single-result demo layout is unchanged.

The running backend reports `provider=anthropic`, `model=claude-sonnet-4-6`,
`input_mode=text_only`, `images_sent=false`, and `ngram.enabled=false`.

Next evaluation should use a larger prespecified validation sample and repeat
paired calls; estimate candidate-oracle coverage separately. Any N-gram/CTC
fusion weights would need calibration within validation and a subsequent locked
evaluation. Do not report this pilot as a new raw OCR result or a heldout-test
improvement.
