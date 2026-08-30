"""
Tests for custom exception class hierarchy.
"""

import sys
import os
import unittest

NLP_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if NLP_DIR not in sys.path:
    sys.path.insert(0, NLP_DIR)

from speech_nlp_engine.exceptions import (
    SpeechNLPError,
    ConfigurationError,
    AudioProcessingError,
    AudioNotFoundError,
    UnsupportedAudioFormatError,
    FFmpegConversionError,
    ModelLoadError,
    TranscriptionError,
    EvaluationError,
)


class TestExceptions(unittest.TestCase):
    def test_exception_inheritance(self):
        for exc_class in (
            ConfigurationError,
            AudioProcessingError,
            AudioNotFoundError,
            UnsupportedAudioFormatError,
            FFmpegConversionError,
            ModelLoadError,
            TranscriptionError,
            EvaluationError,
        ):
            with self.subTest(exc=exc_class):
                err = exc_class("Test error message")
                self.assertIsInstance(err, SpeechNLPError)
                self.assertEqual(str(err), "Test error message")

    def test_audio_processing_specialization(self):
        for sub_exc in (
            AudioNotFoundError,
            UnsupportedAudioFormatError,
            FFmpegConversionError,
        ):
            with self.subTest(sub=sub_exc):
                err = sub_exc("Audio issue")
                self.assertIsInstance(err, AudioProcessingError)


if __name__ == "__main__":
    unittest.main()
