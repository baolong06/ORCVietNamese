import copy
import math
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from ngram_language import BOS, EOS, NgramModel, annotate_candidates, checksum, tokenize, train_model


class NgramTests(unittest.TestCase):
    def model(self):
        texts = ["khắc phục tình trạng quan liêu ."] * 8 + ["trình bày báo cáo ."] * 3
        artifact = train_model(texts, "test-train")
        return NgramModel(artifact, "test-train"), artifact

    def test_context_distributions_are_normalized_and_unseen_text_is_finite(self):
        model, _ = self.model()
        for context in ([], [BOS], [BOS, BOS], ["tình", "trạng"], ["chưa", "gặp"]):
            self.assertAlmostEqual(sum(model.probability(w, context) for w in model.vocabulary), 1.0)
        self.assertGreater(model.probability("tình", ["khắc", "phục"]),
                           model.probability("trình", ["khắc", "phục"]))
        self.assertTrue(math.isfinite(model.score("Nguyễn Qwerty 12345")['ngram_log_probability']))
        self.assertGreater(model.score("Nguyễn Qwerty 12345")['ngram_oov_ratio'], 0)

    def test_sentence_boundaries_unicode_and_punctuation_are_preserved(self):
        self.assertEqual(tokenize("TÌNH tra\u0323ng 12,5%"), ["tình", "trạng", "12", ",", "5", "%"])
        artifact = train_model(["a b", "c d"], "test-train", minimum_count=1)
        self.assertNotIn("b\u0001c", artifact['trigrams'])
        self.assertEqual(artifact['bigrams']['b'], {EOS: 1})
        self.assertEqual(artifact['trigrams'][BOS + "\u0001" + BOS], {"a": 1, "c": 1})

    def test_train_provenance_and_artifact_integrity_are_required(self):
        _, original = self.model()
        damaged = copy.deepcopy(original)
        damaged['unigrams']['trình'] += 1
        with self.assertRaisesRegex(ValueError, "checksum"):
            NgramModel(damaged, "test-train")
        for name, value in (("split", "val"), ("split", "test"), ("train_manifest_sha256", "wrong")):
            data = copy.deepcopy(original)
            data[name] = value
            data['content_sha256'] = checksum({k: v for k, v in data.items() if k != 'content_sha256'})
            with self.assertRaisesRegex(ValueError, "train split"):
                NgramModel(data, "test-train")

    def test_annotation_adds_only_scores_and_never_reorders_or_rewrites(self):
        model, _ = self.model()
        candidates = [{"text": "khắc phục trình trạng quan liêu .", "candidate_id": "c0"},
                      {"text": "khắc phục tình trạng quan liêu .", "candidate_id": "c1"}]
        original = copy.deepcopy(candidates)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'model.json'
            path.write_text('{}')
            with patch.dict(os.environ, {"OCR_NGRAM_ENABLED": "1", "OCR_NGRAM_MODEL": str(path)}), \
                 patch('ngram_language.load_model', return_value=model):
                result, status = annotate_candidates(candidates)
        self.assertEqual(candidates, original)
        self.assertEqual(status['status'], 'used')
        self.assertEqual([c['candidate_id'] for c in result], ['c0', 'c1'])
        self.assertGreater(result[1]['ngram_mean_log_probability'], result[0]['ngram_mean_log_probability'])

    def test_disabled_missing_or_invalid_model_keeps_candidates(self):
        candidates = [{"text": "chữ Việt"}]
        with tempfile.TemporaryDirectory() as tmp:
            for enabled, expected in (("0", "disabled"), ("1", "unavailable")):
                with patch.dict(os.environ, {"OCR_NGRAM_ENABLED": enabled, "OCR_NGRAM_MODEL": str(Path(tmp)/'missing')}):
                    result, status = annotate_candidates(candidates)
                    self.assertEqual(result, candidates)
                    self.assertEqual(status['status'], expected)


if __name__ == '__main__':
    unittest.main()
