"""
Unit tests for SpeechMetricsService: WPM, pace labels, pauses, duration labels, and score boundaries.
"""

import os
import sys
import unittest

NLP_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if NLP_DIR not in sys.path:
    sys.path.insert(0, NLP_DIR)

from speech_nlp_engine.speech_metrics import SpeechMetricsService


class TestSpeechMetricsService(unittest.TestCase):
    def setUp(self):
        self.service = SpeechMetricsService(
            min_acceptable_duration=30.0,
            max_acceptable_duration=180.0,
            long_pause_threshold=2.0,
            min_pause_gap=0.5,
        )

    # --------------------------------------------------------------------------
    # 1. WPM CALCULATION
    # --------------------------------------------------------------------------
    def test_wpm_calculation(self):
        # 120 words in 60 seconds = 120.0 WPM
        wpm = self.service.calculate_wpm(120, 60.0)
        self.assertEqual(wpm, 120.0)

        # 60 words in 30 seconds = 120.0 WPM
        wpm_half_min = self.service.calculate_wpm(60, 30.0)
        self.assertEqual(wpm_half_min, 120.0)

        # 0 words in 10 seconds = 0.0 WPM
        zero_wpm = self.service.calculate_wpm(0, 10.0)
        self.assertEqual(zero_wpm, 0.0)

        # Duration = 0.0 protects against ZeroDivisionError
        safe_div = self.service.calculate_wpm(10, 0.0)
        self.assertGreater(safe_div, 0.0)

    # --------------------------------------------------------------------------
    # 2. PACE LABELS
    # --------------------------------------------------------------------------
    def test_pace_labels(self):
        # Below 100 WPM: slow
        self.assertEqual(self.service.calculate_pace_label(85.0), "slow")
        self.assertEqual(self.service.calculate_pace_label(99.9), "slow")

        # 100-150 WPM: comfortable
        self.assertEqual(self.service.calculate_pace_label(100.0), "comfortable")
        self.assertEqual(self.service.calculate_pace_label(135.0), "comfortable")
        self.assertEqual(self.service.calculate_pace_label(150.0), "comfortable")

        # 151-160 WPM: slightly fast
        self.assertEqual(self.service.calculate_pace_label(150.1), "slightly fast")
        self.assertEqual(self.service.calculate_pace_label(155.0), "slightly fast")
        self.assertEqual(self.service.calculate_pace_label(160.0), "slightly fast")

        # Above 160 WPM: fast
        self.assertEqual(self.service.calculate_pace_label(160.1), "fast")
        self.assertEqual(self.service.calculate_pace_label(220.0), "fast")

    # --------------------------------------------------------------------------
    # 3. ANSWER DURATION LABELS
    # --------------------------------------------------------------------------
    def test_duration_labels(self):
        # Below 30s: too short
        self.assertEqual(self.service.calculate_duration_label(15.0), "too short")
        self.assertEqual(self.service.calculate_duration_label(29.9), "too short")

        # 30s-180s: acceptable
        self.assertEqual(self.service.calculate_duration_label(30.0), "acceptable")
        self.assertEqual(self.service.calculate_duration_label(90.0), "acceptable")
        self.assertEqual(self.service.calculate_duration_label(180.0), "acceptable")

        # Above 180s: too long
        self.assertEqual(self.service.calculate_duration_label(180.1), "too long")
        self.assertEqual(self.service.calculate_duration_label(300.0), "too long")

    # --------------------------------------------------------------------------
    # 4. PAUSE DETECTION & LONG PAUSES (> 2.0s)
    # --------------------------------------------------------------------------
    def test_pause_detection_and_long_pauses(self):
        segments = [
            {"id": 0, "start": 0.0, "end": 4.0},
            {"id": 1, "start": 5.0, "end": 8.0},    # Gap = 1.0s (normal pause, >= 0.5s)
            {"id": 2, "start": 8.2, "end": 10.0},   # Gap = 0.2s (sub-threshold, < 0.5s)
            {"id": 3, "start": 13.0, "end": 16.0},  # Gap = 3.0s (long pause, > 2.0s)
        ]

        pause_data = self.service.calculate_pauses(segments)

        # Expected: Gap 1 (1.0s) + Gap 3 (3.0s) = 4.0s total pauses
        self.assertEqual(pause_data["pause_count"], 2)
        self.assertEqual(pause_data["total_pause_duration"], 4.0)

        # Expected: exactly 1 long pause (> 2.0s)
        self.assertEqual(pause_data["long_pauses_count"], 1)
        self.assertEqual(len(pause_data["long_pauses"]), 1)
        self.assertEqual(pause_data["long_pauses"][0]["duration"], 3.0)
        self.assertEqual(pause_data["long_pauses"][0]["start"], 10.0)
        self.assertEqual(pause_data["long_pauses"][0]["end"], 13.0)

    def test_empty_or_single_segment_pauses(self):
        self.assertEqual(self.service.calculate_pauses([])["pause_count"], 0)
        self.assertEqual(
            self.service.calculate_pauses([{"start": 0.0, "end": 5.0}])["pause_count"], 0
        )

    # --------------------------------------------------------------------------
    # 5. FILLER WORDS PER MINUTE
    # --------------------------------------------------------------------------
    def test_filler_wpm(self):
        # 4 fillers in 60 seconds = 4.0 FWPM
        self.assertEqual(self.service.calculate_filler_wpm(4, 60.0), 4.0)
        # 2 fillers in 30 seconds = 4.0 FWPM
        self.assertEqual(self.service.calculate_filler_wpm(2, 30.0), 4.0)
        # 0 fillers in 60 seconds = 0.0 FWPM
        self.assertEqual(self.service.calculate_filler_wpm(0, 60.0), 0.0)

    # --------------------------------------------------------------------------
    # 6. SCORE BOUNDARIES (0 to 100)
    # --------------------------------------------------------------------------
    def test_score_boundaries(self):
        # Flawless delivery: comfortable pace, 0 fillers, 0 long pauses, acceptable duration
        max_score = self.service.calculate_delivery_score(
            wpm=135.0,
            pace_label="comfortable",
            duration_label="acceptable",
            filler_wpm=0.0,
            long_pauses_count=0,
        )
        self.assertEqual(max_score, 100.0)

        # Highly disfluent answer with penalties on every axis
        min_score = self.service.calculate_delivery_score(
            wpm=220.0,
            pace_label="fast",
            duration_label="too short",
            filler_wpm=25.0,
            long_pauses_count=10,
        )
        # Should be bounded to minimum 0.0
        self.assertEqual(min_score, 0.0)

        # Intermediate score
        mid_score = self.service.calculate_delivery_score(
            wpm=155.0,
            pace_label="slightly fast",  # -10
            duration_label="acceptable", # -0
            filler_wpm=2.0,              # -6
            long_pauses_count=1,         # -5
        )
        self.assertEqual(mid_score, 79.0)

    # --------------------------------------------------------------------------
    # 7. FULL COMPUTE METRICS AND FEEDBACK
    # --------------------------------------------------------------------------
    def test_compute_metrics_and_feedback(self):
        segments = [
            {"id": 0, "start": 0.0, "end": 20.0},
            {"id": 1, "start": 21.0, "end": 50.0},
        ]
        result = self.service.compute_metrics(
            audio_duration=50.0,
            word_count=110,
            segments=segments,
            filler_word_count=2,
        )

        self.assertIn("words_per_minute", result)
        self.assertIn("pace_label", result)
        self.assertIn("total_pause_duration", result)
        self.assertIn("pause_count", result)
        self.assertIn("long_pauses_count", result)
        self.assertIn("filler_words_per_minute", result)
        self.assertIn("answer_duration_label", result)
        self.assertIn("speech_delivery_score", result)
        self.assertIn("feedback", result)

        self.assertEqual(result["pace_label"], "comfortable")
        self.assertEqual(result["answer_duration_label"], "acceptable")
        self.assertGreater(result["speech_delivery_score"], 0.0)
        self.assertLessEqual(result["speech_delivery_score"], 100.0)

        # Feedback should cover pace, pauses, duration, and fillers
        feedback_categories = {fb["category"] for fb in result["feedback"]}
        self.assertTrue({"pace", "pauses", "duration", "fillers"}.issubset(feedback_categories))


if __name__ == "__main__":
    unittest.main()
