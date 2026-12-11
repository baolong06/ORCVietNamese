# Train-only OCR trigram model

This local CPU model adds language likelihood scores to existing OCR candidates.
It never generates new words, changes candidate order/text, reads images, or
replaces the visual HTR model. Claude still returns allowlisted candidate IDs.

The source is the selected checkpoint's locked line-level `train.tsv`: 5,475
rows, SHA-256 `0de3b726780cf6b6dce41996c543ad3372d853f3f2f4673b09f0c0d2759d2b73`.
No validation/test labels are included. There are 2,266 prediction categories.
Tokens are NFC/casefold Vietnamese syllables plus punctuation. Singleton tokens
map to `<unk>`; line boundaries reset context. Smoothing uses Witten-Bell
interpolation above a Lidstone unigram. See the research note for the equation.

`language_model.json` contains counts, source provenance and its canonical
content SHA-256 `4f5058837d6d05b748ff20858f370f7e261356abf16aac6888d59044bee68b4c`.
The loader validates the checksum, train hash, split, order and tokenizer.

The backend flag is **off by default**:

```dotenv
OCR_NGRAM_ENABLED=0
OCR_NGRAM_MODEL=models/ocr-ngram/language_model.json
```

Set `OCR_NGRAM_ENABLED=1` and restart for an explicit experiment. Missing or
invalid artifacts fall back to the existing candidate selector. The web UI
does not add logs or extra result panels. The raw OCR benchmark is unchanged.

Reproduction commands, sources, limits and pilot results are documented in
[the research note](../../docs/ngram_ocr_research_2026-12-01.md).
