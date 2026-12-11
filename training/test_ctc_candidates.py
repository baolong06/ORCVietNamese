import math
import unittest

import numpy as np
from ctc_candidates import visual_hypotheses


class CandidateTests(unittest.TestCase):
    def test_beam_sums_blank_and_repeated_character_alignments(self):
        rows=np.array([[0.4,0.6],[0.4,0.6]])
        candidates=visual_hypotheses(rows,["a"])
        self.assertEqual(candidates[0]["text"],"a")
        self.assertAlmostEqual(candidates[0]["ctc_log_probability"],math.log(0.84),places=3)

    def test_repeated_letters_separated_by_blank_are_kept(self):
        rows=np.array([[0.01,0.99],[0.99,0.01],[0.01,0.99]])
        candidates=visual_hypotheses(rows,["a"])
        self.assertEqual(candidates[0]["text"],"aa")

    def test_multiple_visual_alternatives_have_no_language_score(self):
        candidates=visual_hypotheses(np.array([[0.1,0.5,0.4]]),["a","á"])
        self.assertEqual({row["text"] for row in candidates},{"a","á"})
        self.assertTrue(all(row["source"]=="visual_ctc_beam" for row in candidates))
        self.assertGreater(candidates[0]["ctc_log_probability"],candidates[1]["ctc_log_probability"])

    def test_invalid_probabilities_are_rejected(self):
        with self.assertRaises(ValueError):
            visual_hypotheses(np.array([[1.2,-0.2]]),["a"])


if __name__=="__main__":
    unittest.main()
