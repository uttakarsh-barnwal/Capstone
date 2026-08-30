"""
Tests for faster-whisper TranscriptionService with mocked models.
"""

import json
import os
import sys
import tempfile
import unittest
from unittest.mock import MagicMock, patch

NLP_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if NLP_DIR not in sys.path:
    sys.path.insert(0, NLP_DIR)

# Ensure 'faster_whisper' can be imported and mocked even if not yet pip-installed
if "faster_whisper" not in sys.modules:
    mock_faster_whisper = MagicMock()
    sys.modules["faster_whisper"] = mock_faster_whisper

from speech_nlp_engine.config import EngineConfig
from speech_nlp_engine.exceptions import (
    AudioNotFoundError,
    UnsupportedAudioFormatError,
    FFmpegConversionError,
    TranscriptionError,
)
from speech_nlp_engine.transcription import TranscriptionService


class DummySegment:
    def __init__(self, id: int, start: float, end: float, text: str):
        self.id = id
        self.start = start
        self.end = end
        self.text = text


class DummyTranscriptionInfo:
    def __init__(self, language: str = "en", duration: float = 7.2):
        self.language = language
        self.duration = duration


class TestTranscriptionService(unittest.TestCase):
    def setUp(self):
        TranscriptionService.clear_model_cache()
        self.config = EngineConfig(whisper_model="base", whisper_device="cpu")
        self.service = TranscriptionService(self.config)
        self.temp_files = []

    def tearDown(self):
        TranscriptionService.clear_model_cache()
        for f in self.temp_files:
            if os.path.exists(f):
                try:
                    os.remove(f)
                except OSError:
                    pass

    def _create_temp_file(self, extension: str) -> str:
        fd, path = tempfile.mkstemp(suffix=extension)
        os.close(fd)
        self.temp_files.append(path)
        return path

    def test_missing_audio_raises_audio_not_found(self):
        non_existent_path = os.path.join(tempfile.gettempdir(), "missing_audio_file.wav")
        if os.path.exists(non_existent_path):
            os.remove(non_existent_path)

        with self.assertRaises(AudioNotFoundError) as ctx:
            self.service.transcribe(non_existent_path)
        self.assertIn("not found", str(ctx.exception).lower())

    def test_unsupported_audio_format_raises_unsupported_error(self):
        txt_path = self._create_temp_file(".txt")
        with self.assertRaises(UnsupportedAudioFormatError) as ctx:
            self.service.transcribe(txt_path)
        self.assertIn("unsupported audio format", str(ctx.exception).lower())

        avi_path = self._create_temp_file(".avi")
        with self.assertRaises(UnsupportedAudioFormatError):
            self.service.transcribe(avi_path)

    def test_supported_formats_and_json_serializable_output(self):
        # Mock WhisperModel behavior on the module
        mock_model_instance = MagicMock()

        def mock_transcribe_call(*args, **kwargs):
            dummy_segments = [
                DummySegment(0, 0.0, 3.5, "Hello and welcome"),
                DummySegment(1, 3.5, 7.2, "to the technical interview."),
            ]
            dummy_info = DummyTranscriptionInfo(language="en", duration=7.2)
            return iter(dummy_segments), dummy_info

        mock_model_instance.transcribe.side_effect = mock_transcribe_call

        with patch.object(sys.modules["faster_whisper"], "WhisperModel", return_value=mock_model_instance):
            # Test each supported extension: .wav, .mp3, .webm, .m4a
            for ext in [".wav", ".mp3", ".webm", ".m4a"]:
                with self.subTest(format=ext):
                    audio_file = self._create_temp_file(ext)
                    result = self.service.transcribe(audio_file)

                    # Verify all 5 required fields are present
                    self.assertIn("transcript", result)
                    self.assertIn("detected_language", result)
                    self.assertIn("duration", result)
                    self.assertIn("processing_time", result)
                    self.assertIn("segments", result)

                    # Verify field types & contents
                    self.assertEqual(result["transcript"], "Hello and welcome to the technical interview.")
                    self.assertEqual(result["detected_language"], "en")
                    self.assertEqual(result["duration"], 7.2)
                    self.assertIsInstance(result["processing_time"], float)
                    self.assertEqual(len(result["segments"]), 2)
                    self.assertEqual(result["segments"][0]["text"], "Hello and welcome")

                    # Verify result is completely JSON serializable
                    serialized = json.dumps(result)
                    self.assertIsInstance(serialized, str)

    def test_model_loaded_once_and_reused(self):
        mock_model_instance = MagicMock()
        mock_whisper_constructor = MagicMock(return_value=mock_model_instance)
        dummy_segments = [DummySegment(0, 0.0, 1.0, "Test")]
        dummy_info = DummyTranscriptionInfo(language="en", duration=1.0)
        mock_model_instance.transcribe.return_value = (iter(dummy_segments), dummy_info)

        audio_1 = self._create_temp_file(".wav")
        audio_2 = self._create_temp_file(".mp3")

        with patch.object(sys.modules["faster_whisper"], "WhisperModel", mock_whisper_constructor):
            # Run transcription twice on the same service
            self.service.transcribe(audio_1)
            self.service.transcribe(audio_2)

            # Run transcription on a new instance with the same config
            service_2 = TranscriptionService(self.config)
            service_2.transcribe(audio_1)

            # WhisperModel constructor must have been called exactly ONCE due to cache
            self.assertEqual(mock_whisper_constructor.call_count, 1)

    @patch("shutil.which", return_value=None)
    def test_ffmpeg_missing_raises_ffmpeg_conversion_error(self, mock_which):
        audio_file = self._create_temp_file(".wav")
        with self.assertRaises(FFmpegConversionError) as ctx:
            self.service.transcribe(audio_file, force_ffmpeg=True)
        self.assertIn("ffmpeg executable not found", str(ctx.exception).lower())

    def test_transcription_failure_raises_transcription_error(self):
        mock_model_instance = MagicMock()
        mock_model_instance.transcribe.side_effect = RuntimeError("Internal CUDA error")

        audio_file = self._create_temp_file(".wav")
        with patch.object(sys.modules["faster_whisper"], "WhisperModel", return_value=mock_model_instance):
            with self.assertRaises(TranscriptionError) as ctx:
                self.service.transcribe(audio_file, force_ffmpeg=False)
            self.assertIn("transcription failed", str(ctx.exception).lower())


if __name__ == "__main__":
    unittest.main()
