"""
Unit tests for TextProcessingService: cleanup, filler detection, word counting, and repetition tracking.
"""

import os
import sys
import unittest

NLP_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if NLP_DIR not in sys.path:
    sys.path.insert(0, NLP_DIR)

from speech_nlp_engine.text_processing import TextProcessingService


class TestTextProcessingService(unittest.TestCase):
    def setUp(self):
        self.service = TextProcessingService()

    def test_raw_transcript_is_preserved_exactly(self):
        raw = "  Um, basically, we used C++ and B-Tree indexing.   "
        result = self.service.process_transcript(raw)
        self.assertEqual(result["raw_transcript"], raw)

    def test_filler_words_and_phrases_detection(self):
        # All required fillers: um, uh, hmm, like, actually, basically, you know, sort of, kind of
        raw = (
            "Um, I think, uh, hmm, like we should actually use a microservice. "
            "Basically, you know, it is sort of complex and kind of risky."
        )
        result = self.service.process_transcript(raw)

        expected_fillers = [
            "um", "uh", "hmm", "like", "actually", "basically", "you know", "sort of", "kind of"
        ]

        self.assertEqual(result["filler_word_count"], 9)
        for filler in expected_fillers:
            with self.subTest(filler=filler):
                self.assertIn(filler, result["filler_words_found"])
                self.assertEqual(result["filler_words_found"][filler], 1)

    def test_case_insensitive_and_multiple_fillers(self):
        raw = "UM, basically we... BASICALLY we used like LIKE python."
        result = self.service.process_transcript(raw)
        self.assertEqual(result["filler_words_found"].get("um"), 1)
        self.assertEqual(result["filler_words_found"].get("basically"), 2)
        self.assertEqual(result["filler_words_found"].get("like"), 2)
        self.assertEqual(result["filler_word_count"], 5)

    def test_word_and_sentence_counts(self):
        raw = "A process has isolated memory. Threads share memory within a process."
        result = self.service.process_transcript(raw)
        # Sentence 1: "A process has isolated memory" (5 words)
        # Sentence 2: "Threads share memory within a process" (6 words)
        # Total = 11 words, 2 sentences
        self.assertEqual(result["word_count"], 11)
        self.assertEqual(result["sentence_count"], 2)
        self.assertEqual(result["average_words_per_sentence"], 5.5)

    def test_empty_and_whitespace_transcripts(self):
        result = self.service.process_transcript("")
        self.assertEqual(result["raw_transcript"], "")
        self.assertEqual(result["cleaned_transcript"], "")
        self.assertEqual(result["word_count"], 0)
        self.assertEqual(result["sentence_count"], 0)
        self.assertEqual(result["average_words_per_sentence"], 0.0)
        self.assertEqual(result["filler_word_count"], 0)
        self.assertEqual(result["filler_words_found"], {})

        ws_result = self.service.process_transcript("   \n\t  ")
        self.assertEqual(ws_result["word_count"], 0)
        self.assertEqual(ws_result["sentence_count"], 0)

    def test_cleanup_and_technical_terms_preservation(self):
        raw = (
            "Um, basically we implemented O(log N) lookup using C++ and a B-Tree. "
            "You know, the RESTful API supports multi-threading."
        )
        result = self.service.process_transcript(raw)
        cleaned = result["cleaned_transcript"]

        # Verify fillers were removed
        self.assertNotIn("Um", cleaned)
        self.assertNotIn("basically", cleaned.lower())
        self.assertNotIn("you know", cleaned.lower())

        # Verify technical terms were preserved
        self.assertIn("O(log N)", cleaned)
        self.assertIn("C++", cleaned)
        self.assertIn("B-Tree", cleaned)
        self.assertIn("RESTful", cleaned)
        self.assertIn("multi-threading", cleaned)

    def test_repeated_words_detection(self):
        raw = "We we decided that the the database was slow."
        result = self.service.process_transcript(raw)

        self.assertIn("we", result["repeated_words"])
        self.assertEqual(result["repeated_words"]["we"], 1)

        self.assertIn("the", result["repeated_words"])
        self.assertEqual(result["repeated_words"]["the"], 1)

        # In cleaned transcript, stutter words should be collapsed
        self.assertIn("We decided that the database was slow.", result["cleaned_transcript"])

    def test_repeated_phrases_detection(self):
        raw = "I think that I think that this architecture is solid and in the in the cloud."
        result = self.service.process_transcript(raw)

        self.assertIn("i think that", result["repeated_phrases"])
        self.assertEqual(result["repeated_phrases"]["i think that"], 1)

        self.assertIn("in the", result["repeated_phrases"])
        self.assertEqual(result["repeated_phrases"]["in the"], 1)


if __name__ == "__main__":
    unittest.main()
