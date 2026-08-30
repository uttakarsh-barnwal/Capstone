# Speech NLP Engine (`speech_nlp_engine`)

A standalone, reusable Python package designed for backend integration in technical and behavioral mock interview platforms.

The module provides an end-to-end evaluation pipeline:
1. **Speech-to-Text Transcription**: Local audio transcription with segment timestamps using `faster-whisper`.
2. **Linguistic & Text Processing**: Text cleaning, disfluency filtering, technical term preservation, filler word tracking, and repetition detection.
3. **Speech Delivery Dynamics**: Words Per Minute (WPM), pacing classification, inter-segment pause detection, long pauses ($> 2.0\text{s}$), and speech delivery scoring.
4. **Semantic & Keyword Evaluation**: Dense vector semantic similarity using `all-MiniLM-L6-v2` (`sentence-transformers`), scikit-learn cosine similarity, lemmatized keyword matching with synonyms, and verbal clarity scoring.
5. **Constructive Feedback Synthesis**: Actionable, rule-based feedback separated into distinct `strengths` and `improvements`.

> [!NOTE]
> **Strictly Local AI & Deterministic Logic**: This module runs completely offline using local models (`faster-whisper` and `sentence-transformers`) and deterministic algorithms. No external LLM APIs (OpenAI, Gemini, Anthropic) or external network dependencies are invoked.

---

## Table of Contents
- [Prerequisites & System Requirements](#prerequisites--system-requirements)
  - [FFmpeg Requirement](#ffmpeg-requirement)
- [Installation](#installation)
- [Configuration](#configuration)
  - [Setting WHISPER\_MODEL](#setting-whisper_model)
- [Backend Integration Example](#backend-integration-example)
- [API Reference](#api-reference)
  - [Inputs](#inputs)
  - [Output Schema](#output-schema)
- [Error Handling & Exceptions](#error-handling--exceptions)
- [Running the Demo](#running-the-demo)
- [Running the Test Suite](#running-the-test-suite)
- [Limitations](#limitations)
- [Ethical Notice & Usage Guidelines](#ethical-notice--usage-guidelines)

---

## Prerequisites & System Requirements

- **Python Version**: Python 3.9+ (tested through Python 3.14).
- **Audio Codec Tooling**: FFmpeg (required for decoding `.webm`, `.m4a`, and non-standard audio formats).

### FFmpeg Requirement

While standard `.wav` files can often be read directly, modern browser-recorded audio (such as `.webm` MediaRecorder streams or `.m4a` files) requires **FFmpeg** to convert or decode audio streams into 16kHz mono PCM audio for Whisper.

If FFmpeg is not installed and an audio format requires conversion, the engine will raise `FFmpegConversionError`.

#### Installing FFmpeg:
- **Windows** (PowerShell):
  ```powershell
  winget install Gyan.FFmpeg
  # or via Chocolatey:
  choco install ffmpeg
  ```
- **macOS** (Homebrew):
  ```bash
  brew install ffmpeg
  ```
- **Ubuntu / Debian**:
  ```bash
  sudo apt update && sudo apt install -y ffmpeg
  ```
- **Verify Installation**:
  ```bash
  ffmpeg -version
  ```

---

## Installation

1. Navigate to the `nlp/` directory and create an isolated virtual environment:
   ```bash
   cd nlp
   python -m venv venv
   ```

2. Activate the virtual environment:
   - **Windows (PowerShell)**:
     ```powershell
     .\venv\Scripts\Activate.ps1
     ```
   - **Linux / macOS**:
     ```bash
     source venv/bin/activate
     ```

3. Install required Python packages:
   ```bash
   pip install -r requirements_nlp.txt
   ```

4. *(Optional)* Download the spaCy English model for enhanced lemmatization:
   ```bash
   python -m spacy download en_core_web_sm
   ```
   *(Note: If spaCy models are not downloaded, the engine automatically uses an internal morphological rule-based fallback without crashing.)*

---

## Configuration

Configuration can be specified via a `.env` file in `nlp/` or passed programmatically via `EngineConfig`.

Copy the provided example template:
```bash
cp .env.example .env
```

### Setting `WHISPER_MODEL`

The Whisper model can be set through:
1. **`.env` file**:
   ```env
   WHISPER_MODEL=base
   ```
2. **Operating System Environment Variable**:
   - Windows (PowerShell):
     ```powershell
     $env:WHISPER_MODEL="base"
     ```
   - Linux / macOS:
     ```bash
     export WHISPER_MODEL="base"
     ```
3. **Programmatic Injection**:
   ```python
   from speech_nlp_engine import EngineConfig, analyze_interview_answer

   config = EngineConfig(whisper_model="small", whisper_device="cuda")
   ```

#### Available Whisper Models:
| Model Name | Size | Speed | Relative Accuracy | Recommended Use |
|---|---|---|---|---|
| `tiny` | ~75 MB | Fastest | Basic | Low-spec environments, fast smoke tests |
| `base` | ~145 MB | Fast | Good | **Recommended default for development & CPU** |
| `small` | ~480 MB | Moderate | High | Recommended for production on CPU/GPU |
| `medium`| ~1.5 GB | Slower | Very High | Production on GPU environments |
| `large` | ~3.0 GB | Slowest | Maximum | Highest precision |

---

## Backend Integration Example

Here is the recommended pattern for integrating the engine into your backend services (FastAPI, Flask, Celery worker, or Django view):

```python
from speech_nlp_engine import (
    analyze_interview_answer,
    SpeechNLPError,
    AudioNotFoundError,
    UnsupportedAudioFormatError,
    FFmpegConversionError,
    TranscriptionError,
)

try:
    result = analyze_interview_answer(
        audio_path="candidate_answer.webm",
        question="What is a REST API?",
        reference_answer="A REST API allows systems to communicate over HTTP using resources and methods such as GET and POST.",
        expected_keywords=["HTTP", "resource", "GET", "POST", "request", "response"],
        question_type="technical"
    )

    print(result)

except AudioNotFoundError as e:
    print(f"Audio file was not found on server storage: {e}")
except UnsupportedAudioFormatError as e:
    print(f"Unsupported audio format provided: {e}")
except FFmpegConversionError as e:
    print(f"Audio format conversion failed (check FFmpeg installation): {e}")
except TranscriptionError as e:
    print(f"Whisper speech-to-text failed: {e}")
except SpeechNLPError as e:
    print(f"General Speech NLP error: {e}")
```

---

## API Reference

### Function Signature

```python
def analyze_interview_answer(
    audio_path: str,
    question: str,
    reference_answer: str,
    expected_keywords: list[str],
    question_type: str = "technical"
) -> dict:
```

### Inputs

| Parameter | Type | Required | Description |
|---|---|---|---|
| `audio_path` | `str` | Yes | Absolute or relative local path to the candidate's audio recording (`.wav`, `.mp3`, `.webm`, `.m4a`). |
| `question` | `str` | Yes | The interview question text presented to the candidate. |
| `reference_answer` | `str` | Yes | The canonical/ideal benchmark answer used for semantic similarity comparison. |
| `expected_keywords` | `list[str]` | Yes | Key domain terms, concepts, or technologies expected in a high-quality answer. |
| `question_type` | `str` | No | `"technical"` (default), `"hr"`, or `"project"`. Controls score weighting. |

### Technical Score Weighting
For technical questions (`question_type="technical"`):
- **Semantic Relevance**: **35%**
- **Keyword Coverage**: **25%**
- **Verbal Clarity**: **20%**
- **Speech Delivery**: **20%**

$$\text{overall} = 0.35 \times \text{relevance} + 0.25 \times \text{keyword\_coverage} + 0.20 \times \text{clarity} + 0.20 \times \text{speech\_delivery}$$

### Output Schema

The return value is a guaranteed **100% JSON-serializable dictionary**:

```json
{
  "transcript": "Um, basically, a REST API allows systems to communicate over HTTP using resources and standard methods like GET and POST to handle requests and responses.",
  "cleaned_transcript": "a REST API allows systems to communicate over HTTP using resources and standard methods like GET and POST to handle requests and responses.",
  "language": "en",
  "scores": {
    "relevance": 88.5,
    "keyword_coverage": 100.0,
    "clarity": 96.0,
    "speech_delivery": 82.0,
    "overall": 91.6
  },
  "speech_metrics": {
    "duration_seconds": 18.2,
    "words_per_minute": 138.5,
    "pace_label": "comfortable",
    "filler_word_count": 2,
    "filler_words_found": [
      "um",
      "basically"
    ],
    "total_pause_seconds": 1.2,
    "long_pause_count": 0
  },
  "matched_keywords": [
    "HTTP",
    "resource",
    "GET",
    "POST",
    "request",
    "response"
  ],
  "missing_keywords": [],
  "strengths": [
    "Strong conceptual relevance (88.5%): Response aligns closely with the reference benchmark.",
    "Exceptional vocabulary: Covered 100% of expected domain keywords.",
    "Ideal speaking pace (138.5 WPM): Maintained a natural, easy-to-follow conversational cadence.",
    "High verbal clarity (96.0%): Sentences were well-structured and direct."
  ],
  "improvements": [
    "Minor filler words (2 detected): Continuing to replace fillers with brief pauses will enhance polish."
  ],
  "metadata": {
    "whisper_model": "base",
    "processing_time_seconds": 0.42
  }
}
```

---

## Error Handling & Exceptions

All engine exceptions inherit from `SpeechNLPError`. Backend developers should catch these domain-specific exceptions to return structured API error codes to client applications.

```text
SpeechNLPError (base)
├── ConfigurationError
├── AudioProcessingError
│   ├── AudioNotFoundError
│   ├── UnsupportedAudioFormatError
│   └── FFmpegConversionError
├── ModelLoadError
├── TranscriptionError
└── EvaluationError
```

### Exception Reference Table

| Exception Class | When Raised | Typical HTTP Status |
|---|---|---|
| `AudioNotFoundError` | The file at `audio_path` does not exist on disk. | `404 Not Found` |
| `UnsupportedAudioFormatError` | The audio file extension is not in `[.wav, .mp3, .webm, .m4a]`. | `415 Unsupported Media Type` |
| `FFmpegConversionError` | FFmpeg is missing from `PATH` or failed during conversion. | `500 Internal Server Error` |
| `TranscriptionError` | `faster-whisper` encountered a decoding or inference error. | `502 Bad Gateway` / `500` |
| `ModelLoadError` | Model weights could not be loaded or CUDA out-of-memory. | `500 Internal Server Error` |
| `EvaluationError` | Dense embeddings or cosine similarity calculation failed. | `500 Internal Server Error` |
| `ConfigurationError` | Invalid thresholds or weights specified in config. | `500 Internal Server Error` |

---

## Running the Demo

A standalone runnable script is provided to verify your setup on a local audio recording:

```bash
python nlp/demo_nlp_engine.py
```

This script:
1. Synthesizes a valid 16kHz WAV audio sample in a temporary folder.
2. Runs `analyze_interview_answer()` on the audio file.
3. Formats and prints the complete JSON output.
4. Cleans up temporary artifacts.

---

## Running the Test Suite

The test suite runs with fully mocked machine-learning models so tests execute in milliseconds without downloading model weights or requiring a GPU:

```bash
python -m unittest discover -s nlp/tests
```

Or using `pytest`:
```bash
pytest nlp/tests -v
```

### Test Suite Structure:
- `tests/test_transcription.py`: Audio format validation, model caching, and mocked Whisper execution.
- `tests/test_text_processing.py`: Raw transcript preservation, filler detection, technical term retention, and repetitions.
- `tests/test_speech_metrics.py`: WPM calculations, pace boundaries, pause detection, and score capping.
- `tests/test_answer_evaluation.py`: Mocked SentenceTransformers, cosine similarity, lemmatization, and synonym matching.
- `tests/test_engine.py`: Full pipeline execution, schema verification, and 35/25/20/20 technical score weighting.
- `tests/test_models.py`, `tests/test_config.py`, `tests/test_exceptions.py`: Dataclass serialization, config overrides, and error hierarchy.

---

## Limitations

1. **Audio Signal Quality**: Whisper performance degrades if candidate audio contains heavy background noise, severe microphone clipping, or low recording volume. Normalizing microphone input at the client level is recommended.
2. **Memory Footprint**:
   - `faster-whisper` (`base` model): Requires ~500 MB RAM.
   - `all-MiniLM-L6-v2`: Requires ~250 MB RAM.
   - For high-concurrency production deployments, ensure server instances have at least 2 GB free RAM per worker process.
3. **Niche Technical Acronyms**: Brand new frameworks or niche internal company terms might not be in the pre-trained embedding vocabulary. Use `expected_keywords` to guarantee scoring recognition.
4. **Cold Start**: The first invocation loads model weights into memory (~1–2 seconds). Subsequent calls reuse the cached model instance and run in sub-second time.

---

## Ethical Notice & Usage Guidelines

> [!IMPORTANT]
> **Speech-Delivery Guidance Only**:
> The quantitative delivery metrics computed by this module (Words Per Minute, pace classifications, pause counts, and speech delivery scores) are **acoustic coaching indicators only**.
>
> They **MUST NOT** be presented, marketed, or utilized as absolute psychological measures of:
> - Confidence or anxiety
> - Personality traits or honesty
> - Emotional stability or sentiment
> - Intelligence or candidate qualification
>
> Pacing, filler word usage, and conversational cadence vary widely and naturally across diverse cultural backgrounds, dialects, non-native English speakers, and neurodivergent candidates. These indicators are intended strictly to provide constructive, actionable tips for verbal pacing and presentation clarity.
