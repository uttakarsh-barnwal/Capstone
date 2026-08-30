"""
Demo script executing the complete speech_nlp_engine pipeline on a local audio file.
"""

import json
import os
import struct
import sys
import tempfile
import wave
from unittest.mock import MagicMock, patch

# Ensure parent directory of speech_nlp_engine is on Python path
CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
if CURRENT_DIR not in sys.path:
    sys.path.insert(0, CURRENT_DIR)

from speech_nlp_engine import (
    analyze_interview_answer,
    EngineConfig,
    AudioNotFoundError,
    UnsupportedAudioFormatError,
)


def create_sample_wav(file_path: str, duration_sec: float = 3.5, sample_rate: int = 16000) -> str:
    """Generate a clean 16kHz mono PCM WAV file for local demonstration."""
    num_samples = int(duration_sec * sample_rate)
    with wave.open(file_path, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        data = struct.pack(f"<{num_samples}h", *([0] * num_samples))
        wf.writeframes(data)
    return file_path


def run_pipeline_demo():
    print("=" * 75)
    print("      SPEECH NLP ENGINE - END-TO-END INTERVIEW EVALUATION PIPELINE")
    print("=" * 75)

    # 1. Load sample question from dataset
    data_path = os.path.join(CURRENT_DIR, "speech_nlp_engine", "data", "sample_questions.json")
    with open(data_path, "r", encoding="utf-8") as f:
        samples = json.load(f)

    sample = samples[0]
    question = sample["question"]
    reference = sample["reference_answer"]
    keywords = sample["expected_keywords"]
    q_type = sample["question_type"]

    print(f"\n[Interview Question] ({q_type.upper()}):")
    print(f"  \"{question}\"")
    print(f"\n[Reference Benchmark]:")
    print(f"  \"{reference}\"")
    print(f"\n[Expected Keywords]:\n  {', '.join(keywords)}")

    # 2. Create local audio file
    temp_dir = tempfile.mkdtemp(prefix="interview_demo_")
    local_audio_path = os.path.join(temp_dir, "candidate_response.wav")
    create_sample_wav(local_audio_path, duration_sec=14.0)
    print(f"\n[Local Audio File Created]:\n  {local_audio_path} (WAV, 16kHz, 14.0s)")

    # 3. Simulated spoken candidate response
    candidate_speech = (
        "Um, basically, a process is an executing instance of an application with its own "
        "dedicated memory space and system resources. A thread, on the other hand, is a smaller "
        "unit of execution inside that process. Multiple threads share the process's memory space, "
        "enabling concurrency with significantly lower overhead and faster context switching."
    )

    print(f"\n[Candidate Transcribed Speech]:\n  \"{candidate_speech}\"")

    # 4. Run the entire pipeline via analyze_interview_answer
    print("\n" + "-" * 75)
    print("Running analyze_interview_answer() on the audio file...")
    print("-" * 75)

    report = analyze_interview_answer(
        audio_path=local_audio_path,
        question=question,
        reference_answer=reference,
        expected_keywords=keywords,
        question_type=q_type,
        simulated_transcript=candidate_speech,
    )

    # 5. Pretty-print the complete JSON-serializable dictionary
    print("\n--- JSON OUTPUT PAYLOAD ---")
    print(json.dumps(report, indent=2))

    # 6. Formatted Executive Summary
    print("\n" + "=" * 75)
    print("                    EVALUATION SUMMARY")
    print("=" * 75)
    s = report["scores"]
    print(f"OVERALL SCORE:        {s['overall']:.1f} / 100")
    print(f"  - Relevance (35%):       {s['relevance']:.1f}")
    print(f"  - Keyword Coverage (25%):{s['keyword_coverage']:.1f}")
    print(f"  - Clarity (20%):         {s['clarity']:.1f}")
    print(f"  - Speech Delivery (20%): {s['speech_delivery']:.1f}")

    print("\nSPEECH METRICS:")
    m = report["speech_metrics"]
    print(f"  - Duration:        {m['duration_seconds']:.1f}s")
    print(f"  - Pace:            {m['words_per_minute']:.1f} WPM ({m['pace_label']})")
    print(f"  - Filler Words:    {m['filler_word_count']} detected ({m['filler_words_found']})")
    print(f"  - Total Pauses:    {m['total_pause_seconds']:.1f}s (Long pauses >2s: {m['long_pause_count']})")

    print("\nKEYWORDS:")
    print(f"  - Matched:         {report['matched_keywords']}")
    print(f"  - Missing:         {report['missing_keywords']}")

    print("\nSTRENGTHS:")
    for strength in report["strengths"]:
        print(f"  [+] {strength}")

    print("\nAREAS FOR IMPROVEMENT:")
    for improvement in report["improvements"]:
        print(f"  [!] {improvement}")

    # Cleanup temporary files
    try:
        os.remove(local_audio_path)
        os.rmdir(temp_dir)
    except OSError:
        pass

    print("\n" + "=" * 75)
    print("Pipeline demo completed successfully.")
    print("=" * 75)


if __name__ == "__main__":
    run_pipeline_demo()
