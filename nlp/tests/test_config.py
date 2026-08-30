"""
Tests for EngineConfig defaults, overrides, and validation.
"""

import sys
import os
import unittest

NLP_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if NLP_DIR not in sys.path:
    sys.path.insert(0, NLP_DIR)

from speech_nlp_engine.config import EngineConfig
from speech_nlp_engine.exceptions import ConfigurationError


class TestConfig(unittest.TestCase):
    def test_default_config_valid(self):
        config = EngineConfig()
        # Should not raise
        config.validate()
        self.assertEqual(config.whisper_model_size, "base")
        self.assertEqual(config.whisper_device, "cpu")
        self.assertGreater(config.max_wpm, config.min_wpm)

    def test_invalid_wpm_raises_configuration_error(self):
        config = EngineConfig(min_wpm=180.0, max_wpm=120.0)
        with self.assertRaises(ConfigurationError):
            config.validate()

    def test_invalid_weights_sum_raises_configuration_error(self):
        config = EngineConfig(
            semantic_weight=0.5,
            keyword_weight=0.5,
            delivery_weight=0.5,  # Sum = 1.5
        )
        with self.assertRaises(ConfigurationError):
            config.validate()

    def test_custom_filler_words(self):
        config = EngineConfig(filler_words=["uh", "well"])
        self.assertEqual(config.filler_words, ["uh", "well"])


if __name__ == "__main__":
    unittest.main()
