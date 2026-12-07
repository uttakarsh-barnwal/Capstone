"""
app/services/speech_service.py
──────────────────────────────
Server-side Speech-to-Text and Delivery Metrics orchestration using
/nlp/speech_nlp_engine (faster-whisper + TextProcessingService + SpeechMetricsService).

Design:
  - Guarded imports so the backend boots cleanly even when faster-whisper is absent.
  - Lazy, thread-safe singletons: the Whisper model loads on first real transcription,
    never at import or app startup.
  - Temp files created during processing are always deleted in `finally`.
"""
from __future__ import annotations

import importlib.util
import logging
import os
import sys
import tempfile
import threading
from pathlib import Path
from typing import Any, Dict, Optional

logger = logging.getLogger(__name__)

# ─── Content-Type to Suffix Mapping ───────────────────────────────────────────

_CONTENT_TYPE_SUFFIX_MAP: Dict[str, str] = {
    "audio/webm": ".webm",
    "audio/wav": ".wav",
    "audio/x-wav": ".wav",
    "audio/wave": ".wav",
    "audio/mpeg": ".mp3",
    "audio/mp4": ".m4a",
    "audio/x-m4a": ".m4a",
}


class SpeechServiceError(Exception):
    """Domain error raised by speech_service so routes avoid importing NLP exceptions."""

    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
        self.message = message


def content_type_to_suffix(content_type: Optional[str]) -> Optional[str]:
    """Strip parameters (e.g. ';codecs=opus') and map MIME type to file suffix."""
    if not content_type:
        return None
    base_type = content_type.split(";", 1)[0].strip().lower()
    return _CONTENT_TYPE_SUFFIX_MAP.get(base_type)


# ─── Guarded Import of speech_nlp_engine ──────────────────────────────────────

_TranscriptionService = None
_TextProcessingService = None
_SpeechMetricsService = None
_EngineConfig = None
_AudioNotFoundError = Exception
_UnsupportedAudioFormatError = Exception
_FFmpegConversionError = Exception
_ModelLoadError = Exception
_TranscriptionError = Exception

try:
    repo_root = Path(__file__).resolve().parent.parent.parent.parent
    nlp_path = repo_root / "nlp"
    if str(nlp_path) not in sys.path:
        sys.path.insert(0, str(nlp_path))

    from speech_nlp_engine.config import EngineConfig as _EngineConfig
    from speech_nlp_engine.exceptions import (
        AudioNotFoundError as _AudioNotFoundError,
        FFmpegConversionError as _FFmpegConversionError,
        ModelLoadError as _ModelLoadError,
        TranscriptionError as _TranscriptionError,
        UnsupportedAudioFormatError as _UnsupportedAudioFormatError,
    )
    from speech_nlp_engine.speech_metrics import SpeechMetricsService as _SpeechMetricsService
    from speech_nlp_engine.text_processing import TextProcessingService as _TextProcessingService
    from speech_nlp_engine.transcription import TranscriptionService as _TranscriptionService

    _NLP_SPEECH_IMPORTED = True
except Exception as exc:
    logger.warning("speech_nlp_engine speech modules unavailable: %s", exc)
    _NLP_SPEECH_IMPORTED = False


# ─── Lazy Thread-Safe Singletons ──────────────────────────────────────────────

_init_lock = threading.Lock()
_model_load_lock = threading.Lock()
_warmup_lock = threading.Lock()
_transcription_service: Any = None
_text_service: Any = None
_metrics_service: Any = None
_model_ready: bool = False
_warmup_in_progress: bool = False


def _get_services():
    """Lazily construct TranscriptionService, TextProcessingService, SpeechMetricsService."""
    global _transcription_service, _text_service, _metrics_service
    if _transcription_service is None or _text_service is None or _metrics_service is None:
        with _init_lock:
            if _transcription_service is None or _text_service is None or _metrics_service is None:
                if not _NLP_SPEECH_IMPORTED or _EngineConfig is None:
                    raise SpeechServiceError(
                        "unavailable",
                        "Speech NLP engine is not available.",
                    )
                try:
                    config = _EngineConfig()
                    config.validate()
                    _transcription_service = _TranscriptionService(config)
                    _text_service = _TextProcessingService()
                    _metrics_service = _SpeechMetricsService(
                        long_pause_threshold=config.pause_threshold_seconds
                    )
                except SpeechServiceError:
                    raise
                except Exception as exc:
                    raise SpeechServiceError(
                        "model_load_error",
                        f"Failed to initialize speech services: {exc}",
                    ) from exc
    return _transcription_service, _text_service, _metrics_service


def is_available() -> bool:
    """
    Return True if speech_nlp_engine and faster_whisper are importable.
    Does NOT require ffmpeg on PATH (PyAV decodes webm/opus directly; ffmpeg is fallback only)
    and does NOT load the Whisper model.
    """
    if not _NLP_SPEECH_IMPORTED:
        return False
    if importlib.util.find_spec("faster_whisper") is None:
        return False
    return True


def is_model_ready() -> bool:
    """Return True if the Whisper model is already loaded in cache (non-blocking)."""
    if not is_available():
        return False
    cache = getattr(_TranscriptionService, "_model_cache", None)
    return bool(_model_ready or (isinstance(cache, dict) and len(cache) > 0))


def _ensure_model_loaded(transcription_svc: Any) -> None:
    """Load the Whisper model once under _model_load_lock, re-checking readiness inside."""
    global _model_ready
    if is_model_ready():
        return
    with _model_load_lock:
        if is_model_ready():
            return
        try:
            transcription_svc.get_model()
            _model_ready = True
        except _ModelLoadError as exc:
            raise SpeechServiceError("model_load_error", str(exc)) from exc
        except Exception as exc:
            raise SpeechServiceError("model_load_error", f"Failed to load Whisper model: {exc}") from exc


def ensure_warmup_started() -> None:
    """
    Start a background daemon thread to warm up the Whisper model if speech is
    available, the model is not yet ready, and no warmup is already running.
    """
    global _warmup_in_progress
    if not is_available() or is_model_ready():
        return

    with _warmup_lock:
        if not is_available() or is_model_ready() or _warmup_in_progress:
            return
        _warmup_in_progress = True

        def _warmup() -> None:
            global _warmup_in_progress
            try:
                logger.info("Starting background Whisper model warmup...")
                transcription_svc, _, _ = _get_services()
                _ensure_model_loaded(transcription_svc)
                logger.info("Whisper model warmup complete.")
            except Exception as exc:
                logger.warning("Whisper model warmup failed (will retry on first request): %s", exc)
            finally:
                with _warmup_lock:
                    _warmup_in_progress = False

        thread = threading.Thread(target=_warmup, daemon=True, name="whisper-preload")
        thread.start()


def preload_model_async() -> None:
    """
    Start a non-blocking daemon thread to warm up the Whisper model at startup
    when WHISPER_PRELOAD is enabled (default 'true') and speech deps are installed.
    """
    if not is_available():
        return
    preload_flag = os.getenv("WHISPER_PRELOAD", "true").strip().lower()
    if preload_flag not in {"1", "true", "yes"}:
        logger.info("WHISPER_PRELOAD is disabled; skipping Whisper warmup.")
        return
    ensure_warmup_started()


def process_audio(audio_bytes: bytes, suffix: str) -> Dict[str, Any]:
    """
    Transcribe raw audio bytes and compute speech delivery metrics.

    Always deletes the temporary audio file in `finally`.
    Raises SpeechServiceError on validation, model-load, or processing failures.
    """
    global _model_ready
    if not is_available():
        raise SpeechServiceError(
            "unavailable",
            "Server-side speech transcription is unavailable (missing faster-whisper).",
        )

    if not audio_bytes:
        raise SpeechServiceError("corrupt_audio", "Empty audio payload.")

    transcription_svc, text_svc, metrics_svc = _get_services()

    tmp_path: Optional[str] = None
    try:
        with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp_file:
            tmp_file.write(audio_bytes)
            tmp_path = tmp_file.name

        _ensure_model_loaded(transcription_svc)
        trans_result = transcription_svc.transcribe(tmp_path)
        _model_ready = True
        raw_transcript = str(trans_result.get("transcript", "") or "").strip()
        duration = float(trans_result.get("duration", 0.0) or 0.0)
        language = str(trans_result.get("detected_language", "en") or "en")
        segments = trans_result.get("segments", []) or []

        text_result = text_svc.process_transcript(raw_transcript)
        cleaned_transcript = str(text_result.get("cleaned_transcript", raw_transcript) or raw_transcript).strip()
        word_count = int(text_result.get("word_count", 0) or 0)
        filler_word_count = int(text_result.get("filler_word_count", 0) or 0)
        filler_words_found = dict(text_result.get("filler_words_found", {}) or {})

        metrics = metrics_svc.compute_metrics(
            audio_duration=duration,
            word_count=word_count,
            segments=segments,
            filler_word_count=filler_word_count,
        )

        return {
            "transcript": cleaned_transcript or raw_transcript,
            "language": language,
            "duration_seconds": round(duration, 2),
            "speech_metrics": {
                "words_per_minute": float(metrics.get("words_per_minute", 0.0)),
                "pace_label": str(metrics.get("pace_label", "")),
                "pause_count": int(metrics.get("pause_count", 0)),
                "long_pauses_count": int(metrics.get("long_pauses_count", 0)),
                "total_pause_duration": float(metrics.get("total_pause_duration", 0.0)),
                "filler_word_count": int(filler_word_count),
                "filler_words_found": filler_words_found,
                "speech_delivery_score": float(metrics.get("speech_delivery_score", 0.0)),
                "answer_duration_label": str(metrics.get("answer_duration_label", "")),
                "feedback": str(metrics.get("feedback", "")),
            },
        }
    except SpeechServiceError:
        raise
    except _ModelLoadError as exc:
        raise SpeechServiceError("model_load_error", str(exc)) from exc
    except (_UnsupportedAudioFormatError, _FFmpegConversionError, _AudioNotFoundError, _TranscriptionError) as exc:
        raise SpeechServiceError("corrupt_audio", str(exc)) from exc
    except Exception as exc:
        logger.exception("Unexpected error during speech processing")
        raise SpeechServiceError("corrupt_audio", f"Audio processing failed: {exc}") from exc
    finally:
        if tmp_path and os.path.exists(tmp_path):
            try:
                os.remove(tmp_path)
            except OSError:
                logger.warning("Failed to remove temporary audio file: %s", tmp_path)
