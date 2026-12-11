import hashlib
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import numpy as np
from semantic_retrieval import ContextIndex, MODEL_ID, MODEL_REVISION, candidate_similarities, retrieve_context


class FakeEncoder:
    def encode(self,texts):
        vectors=np.zeros((len(texts),384),dtype=np.float32)
        vectors[:,0]=1
        return vectors


class RetrievalTests(unittest.TestCase):
    def index(self,path,split="train"):
        vectors=np.zeros((2,384),dtype=np.float32)
        vectors[0,0]=1;vectors[1,1]=1
        np.save(path/'vectors.npy',vectors,allow_pickle=False)
        data={"version":1,"split":split,"model_id":MODEL_ID,"revision":MODEL_REVISION,
            "texts":["nâng cao chất lượng giáo dục tại địa phương","thời tiết ngày mai có mưa"],
            "vectors_sha256":hashlib.sha256((path/'vectors.npy').read_bytes()).hexdigest()}
        (path/'index.json').write_text(json.dumps(data,ensure_ascii=False),encoding='utf-8')
        return ContextIndex(path,FakeEncoder())

    def test_cosine_neighbors_require_shared_lexical_context(self):
        with tempfile.TemporaryDirectory() as tmp:
            index=self.index(Path(tmp))
            matches=index.search("chất lượng giáo dục tại địa phương")
            self.assertEqual(len(matches),1)
            self.assertEqual(matches[0]["cosine_similarity"],1)
            self.assertTrue(matches[0]["reference_only"])
            self.assertEqual(index.search("sản lượng nông nghiệp tăng mạnh"),[])

    def test_validation_or_test_index_is_rejected(self):
        for split in ['val','test']:
            with tempfile.TemporaryDirectory() as tmp:
                with self.assertRaisesRegex(ValueError,"train-only"):
                    self.index(Path(tmp),split)

    def test_index_corruption_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);self.index(root)
            with (root/'vectors.npy').open('ab') as stream:stream.write(b'bad')
            with self.assertRaisesRegex(ValueError,"checksum"):
                ContextIndex(root,FakeEncoder())

    def test_candidate_to_context_scores_are_distinct_from_similarity_to_raw_ocr(self):
        class ContextEncoder:
            def encode(self, texts):
                vectors = np.zeros((len(texts), 384), dtype=np.float32)
                for i, text in enumerate(texts):
                    vectors[i, 0 if text == "OCR gốc" else 1] = 1
                return vectors

        with tempfile.TemporaryDirectory() as tmp:
            index = self.index(Path(tmp))
            index.encoder = ContextEncoder()
            candidates = [{"text": "OCR gốc"}, {"text": "ứng viên sửa"}]
            contexts = [{"id": "train-context-1", "text": "ngữ cảnh liên quan"}]
            with patch.dict(os.environ, {"OCR_SEMANTIC_ENABLED": "1", "OCR_SEMANTIC_INDEX": tmp}), \
                 patch("semantic_retrieval.load_index", return_value=index):
                scored = candidate_similarities("OCR gốc", candidates, contexts)
            self.assertEqual(scored[0]["semantic_similarity_to_ocr"], 1)
            self.assertEqual(scored[0]["semantic_similarity_to_context"], 0)
            self.assertEqual(scored[1]["semantic_similarity_to_ocr"], 0)
            self.assertEqual(scored[1]["semantic_similarity_to_context"], 1)
            self.assertEqual(scored[1]["closest_context_id"], "train-context-1")
            self.assertNotIn("semantic_similarity_to_ocr", candidates[0])

    def test_disabled_or_missing_embeddings_keep_text_candidates(self):
        candidates = [{"text": "chữ Việt"}]
        with tempfile.TemporaryDirectory() as tmp:
            for enabled, status in (("0", "disabled"), ("1", "unavailable")):
                with self.subTest(enabled=enabled), patch.dict(os.environ, {
                    "OCR_SEMANTIC_ENABLED": enabled, "OCR_SEMANTIC_INDEX": tmp}):
                    self.assertEqual(candidate_similarities("chữ Việt", candidates), candidates)
                    contexts, metadata = retrieve_context("chữ Việt")
                    self.assertEqual(contexts, [])
                    self.assertEqual(metadata["status"], status)


if __name__=="__main__":
    unittest.main()
