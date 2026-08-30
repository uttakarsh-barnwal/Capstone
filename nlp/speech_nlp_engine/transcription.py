"""
Audio transcription module integrating faster-whisper.
"""

import os
import shutil
import subprocess
import tempfile
import time
from typing import Dict, Any, List, Optional

from speech_nlp_engine.config import EngineConfig
from speech_nlp_engine.exceptions import (
    AudioNotFoundError,
    UnsupportedAudioFormatError,
    FFmpegConversionError,
    TranscriptionError,
    ModelLoadError,
)
from speech_nlp_engine.models import (
    TranscriptionResult,
    TranscriptionSegment,
    WordTimestamp,
)


class TranscriptionService:
    """
    Production-grade speech-to-text service using faster-whisper.
    Loads and caches Whisper models for reuse across transcriptions.
    """

    SUPPORTED_FORMATS = {".wav", ".mp3", ".webm", ".m4a"}

    # Class-level cache to ensure models are loaded only once across instances
    _model_cache: Dict[str, Any] = {}

    def __init__(self, config: Optional[EngineConfig] = None):
        self.config = config or EngineConfig()

    @classmethod
    def clear_model_cache(cls) -> None:
        """Utility method to clear cached model instances (useful in tests)."""
        cls._model_cache.clear()

    def get_model(self) -> Any:
        """
        Retrieve or load the faster-whisper WhisperModel once and cache it for reuse.
        """
        model_name = self.config.whisper_model
        device = self.config.whisper_device
        compute_type = self.config.whisper_compute_type
        cache_key = f"{model_name}_{device}_{compute_type}"

        if cache_key in self._model_cache:
            return self._model_cache[cache_key]

        try:
            from faster_whisper import WhisperModel  # type: ignore
            model = WhisperModel(
                model_size_or_path=model_name,
                device=device,
                compute_type=compute_type,
            )
            self._model_cache[cache_key] = model
            return model
        except ImportError:
            raise ModelLoadError(
                "faster-whisper package is not installed. Install via `pip install faster-whisper`."
            )
        except Exception as e:
            raise ModelLoadError(
                f"Failed to load faster-whisper model '{model_name}': {str(e)}"
            ) from e

    def convert_with_ffmpeg(self, input_path: str, output_path: Optional[str] = None) -> str:
        """
        Convert audio file to standardized 16kHz mono WAV using ffmpeg when necessary.

        Args:
            input_path: Source audio path.
            output_path: Destination path. If None, a temporary WAV file is generated.

        Returns:
            str: Path to converted audio file.

        Raises:
            FFmpegConversionError: If ffmpeg is missing or conversion command fails.
        """
        ffmpeg_bin = shutil.which("ffmpeg")
        if not ffmpeg_bin:
            raise FFmpegConversionError(
                "ffmpeg executable not found in system PATH. Please install FFmpeg to enable audio conversion."
            )

        if output_path is None:
            fd, output_path = tempfile.mkstemp(suffix=".wav")
            os.close(fd)

        cmd = [
            ffmpeg_bin,
            "-y",
            "-i",
            input_path,
            "-ar",
            "16000",
            "-ac",
            "1",
            "-c:a",
            "pcm_s16le",
            output_path,
        ]

        try:
            process = subprocess.run(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                check=False,
                text=True,
            )
            if process.returncode != 0:
                raise FFmpegConversionError(
                    f"FFmpeg conversion failed with return code {process.returncode}: {process.stderr.strip()}"
                )
            return output_path
        except Exception as e:
            if isinstance(e, FFmpegConversionError):
                raise
            raise FFmpegConversionError(f"Error executing FFmpeg conversion: {str(e)}") from e

    def transcribe(
        self,
        audio_path: str,
        force_ffmpeg: bool = False,
        beam_size: int = 5,
    ) -> Dict[str, Any]:
        """
        Transcribe a local audio file using faster-whisper.

        Args:
            audio_path: Local path to an audio file (.wav, .mp3, .webm, .m4a).
            force_ffmpeg: Explicitly run FFmpeg conversion prior to transcription.
            beam_size: Beam search width for decoding.

        Returns:
            dict: JSON-serializable dictionary containing:
                - transcript (str)
                - detected_language (str)
                - duration (float)
                - processing_time (float)
                - segments (list of dicts with start, end, text)

        Raises:
            AudioNotFoundError: Audio file does not exist.
            UnsupportedAudioFormatError: File extension not supported.
            FFmpegConversionError: If ffmpeg conversion fails.
            TranscriptionError: If faster-whisper transcription fails.
        """
        # 1. Validate audio file existence
        if not audio_path or not os.path.isfile(audio_path):
            raise AudioNotFoundError(f"Audio file not found: {audio_path}")

        # 2. Validate file format
        ext = os.path.splitext(audio_path)[1].lower()
        if ext not in self.SUPPORTED_FORMATS:
            raise UnsupportedAudioFormatError(
                f"Unsupported audio format '{ext}'. Supported formats: {sorted(self.SUPPORTED_FORMATS)}"
            )

        # 3. Handle optional FFmpeg conversion if forced
        file_to_process = audio_path
        temp_converted_file: Optional[str] = None
        if force_ffmpeg:
            temp_converted_file = self.convert_with_ffmpeg(audio_path)
            file_to_process = temp_converted_file

        start_time = time.perf_counter()

        try:
            model = self.get_model()

            try:
                segments_iter, info = model.transcribe(
                    file_to_process,
                    language=self.config.whisper_language,
                    beam_size=beam_size,
                )
            except Exception as direct_err:
                ffmpeg_available = bool(shutil.which("ffmpeg"))
                # If direct decoding failed, ffmpeg is available, and conversion wasn't already forced
                if not force_ffmpeg and ffmpeg_available and ext != ".wav":
                    try:
                        temp_converted_file = self.convert_with_ffmpeg(audio_path)
                        file_to_process = temp_converted_file
                        segments_iter, info = model.transcribe(
                            file_to_process,
                            language=self.config.whisper_language,
                            beam_size=beam_size,
                        )
                    except Exception as fallback_err:
                        raise TranscriptionError(
                            f"Transcription failed after audio conversion: {str(fallback_err)}"
                        ) from fallback_err
                else:
                    raise TranscriptionError(f"Transcription failed: {str(direct_err)}") from direct_err

            segments_list: List[Dict[str, Any]] = []
            transcript_parts: List[str] = []

            for seg in segments_iter:
                text = seg.text.strip()
                seg_dict = {
                    "id": getattr(seg, "id", len(segments_list)),
                    "start": round(float(seg.start), 2),
                    "end": round(float(seg.end), 2),
                    "text": text,
                }
                segments_list.append(seg_dict)
                if text:
                    transcript_parts.append(text)

            processing_time = round(time.perf_counter() - start_time, 2)
            full_transcript = " ".join(transcript_parts)
            duration = round(
                float(getattr(info, "duration", (segments_list[-1]["end"] if segments_list else 0.0))),
                2,
            )
            detected_language = str(getattr(info, "language", self.config.whisper_language))

            return {
                "transcript": full_transcript,
                "detected_language": detected_language,
                "duration": duration,
                "processing_time": processing_time,
                "segments": segments_list,
            }

        except (AudioNotFoundError, UnsupportedAudioFormatError, FFmpegConversionError, TranscriptionError):
            raise
        except Exception as e:
            raise TranscriptionError(f"Transcription failed: {str(e)}") from e
        finally:
            if temp_converted_file and os.path.exists(temp_converted_file):
                try:
                    os.remove(temp_converted_file)
                except OSError:
                    pass


class Transcriber:
    """
    Adapter class maintaining compatibility with the core SpeechNLPEngine.
    Delegates transcription work to TranscriptionService.
    """

    def __init__(self, config: Optional[EngineConfig] = None):
        self.config = config or EngineConfig()
        self.service = TranscriptionService(self.config)

    def load_model(self) -> Any:
        return self.service.get_model()

    def transcribe_audio(
        self, audio_path: str, simulated_transcript: Optional[str] = None
    ) -> TranscriptionResult:
        """
        Transcribe audio and return typed TranscriptionResult dataclass.
        """
        if simulated_transcript is not None:
            text = simulated_transcript
            return TranscriptionResult(
                transcript=text,
                language=self.config.whisper_language,
                duration_seconds=15.0,
                segments=[
                    TranscriptionSegment(
                        id=0,
                        start=0.0,
                        end=15.0,
                        text=text,
                        words=[],
                    )
                ],
                confidence=0.95,
            )

        # Delegate to TranscriptionService
        data = self.service.transcribe(audio_path)
        segments = [
            TranscriptionSegment(
                id=s["id"],
                start=s["start"],
                end=s["end"],
                text=s["text"],
                words=[],
            )
            for s in data["segments"]
        ]
        return TranscriptionResult(
            transcript=data["transcript"],
            language=data["detected_language"],
            duration_seconds=data["duration"],
            segments=segments,
            confidence=1.0,
        )
