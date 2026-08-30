"""
Speech delivery metrics computation (WPM, pace label, pauses, filler rate, delivery score).

IMPORTANT ETHICAL & EVALUATIVE DISCLAIMER:
--------------------------------------------------------------------------------
The metrics calculated by this service (words per minute, pace labels, pause durations,
filler rates, and speech delivery scores) are strictly quantitative speech-delivery
indicators. They are designed exclusively to help candidates identify speaking pacing,
clarity, and verbal habits.

THEY MUST NOT BE PRESENTED OR INTERPRETED AS ABSOLUTE MEASURES OF CANDIDATE
CONFIDENCE, PERSONALITY, INTELLIGENCE, EMOTIONAL STATE, HONESTY, OR COMPETENCE.
Conversational styles, accents, neurodiversity, and cultural speech variations
naturally differ and cannot be reduced to acoustic delivery metrics alone.
--------------------------------------------------------------------------------
"""

from typing import Dict, List, Optional, Any, Union
from speech_nlp_engine.config import EngineConfig
from speech_nlp_engine.models import TranscriptionResult, SpeechMetrics
from speech_nlp_engine.text_processing import tokenize_words, detect_filler_words


class SpeechMetricsService:
    """
    Service for calculating speech delivery dynamics:
    - Words Per Minute (WPM) and pace classification.
    - Inter-segment pause analysis and long pause (>2s) detection.
    - Filler words per minute.
    - Answer duration classification (too short, acceptable, too long).
    - Composite speech delivery score (0-100).
    - Rule-based actionable coaching feedback across delivery dimensions.
    """

    def __init__(
        self,
        min_acceptable_duration: float = 30.0,
        max_acceptable_duration: float = 180.0,
        long_pause_threshold: float = 2.0,
        min_pause_gap: float = 0.5,
    ):
        self.min_acceptable_duration = min_acceptable_duration
        self.max_acceptable_duration = max_acceptable_duration
        self.long_pause_threshold = long_pause_threshold
        self.min_pause_gap = min_pause_gap

    def calculate_wpm(self, word_count: int, duration_seconds: float) -> float:
        """
        Calculate speaking pace in words per minute.
        """
        safe_duration = max(duration_seconds, 0.1)
        return round((word_count / safe_duration) * 60.0, 2)

    def calculate_pace_label(self, wpm: float) -> str:
        """
        Classify pacing according to target boundaries:
        - Below 100 WPM: 'slow'
        - 100-150 WPM: 'comfortable'
        - 151-160 WPM: 'slightly fast'
        - Above 160 WPM: 'fast'
        """
        if wpm < 100.0:
            return "slow"
        elif wpm <= 150.0:
            return "comfortable"
        elif wpm <= 160.0:
            return "slightly fast"
        else:
            return "fast"

    def calculate_duration_label(self, duration_seconds: float) -> str:
        """
        Classify total answer duration:
        - < min_acceptable_duration (default 30s): 'too short'
        - Between min and max (30s-180s): 'acceptable'
        - > max_acceptable_duration (default 180s): 'too long'
        """
        if duration_seconds < self.min_acceptable_duration:
            return "too short"
        elif duration_seconds <= self.max_acceptable_duration:
            return "acceptable"
        else:
            return "too long"

    def calculate_pauses(
        self, segments: List[Any]
    ) -> Dict[str, Any]:
        """
        Compute total pause duration and detect long pauses (> 2.0s) from gaps between Whisper segments.

        Args:
            segments: List of Whisper segments (dicts or objects with 'start' and 'end').

        Returns:
            dict with total_pause_duration, pause_count, long_pauses_count, long_pauses.
        """
        total_pause_duration = 0.0
        pause_count = 0
        long_pauses: List[Dict[str, float]] = []

        if not segments or len(segments) < 2:
            return {
                "total_pause_duration": 0.0,
                "pause_count": 0,
                "long_pauses_count": 0,
                "long_pauses": [],
            }

        # Normalize segment access (supports dict or object attributes)
        def get_time(seg, key):
            if isinstance(seg, dict):
                return float(seg.get(key, 0.0))
            return float(getattr(seg, key, 0.0))

        for i in range(len(segments) - 1):
            end_prev = get_time(segments[i], "end")
            start_next = get_time(segments[i + 1], "start")
            gap = start_next - end_prev

            if gap >= self.min_pause_gap:
                pause_count += 1
                total_pause_duration += gap
                if gap > self.long_pause_threshold:
                    long_pauses.append({
                        "start": round(end_prev, 2),
                        "end": round(start_next, 2),
                        "duration": round(gap, 2),
                    })

        return {
            "total_pause_duration": round(total_pause_duration, 2),
            "pause_count": pause_count,
            "long_pauses_count": len(long_pauses),
            "long_pauses": long_pauses,
        }

    def calculate_filler_wpm(self, filler_count: int, duration_seconds: float) -> float:
        """
        Calculate filler word frequency per minute.
        """
        safe_duration = max(duration_seconds, 0.1)
        return round((filler_count / safe_duration) * 60.0, 2)

    def calculate_delivery_score(
        self,
        wpm: float,
        pace_label: str,
        duration_label: str,
        filler_wpm: float,
        long_pauses_count: int,
    ) -> float:
        """
        Compute an aggregate speech delivery score from 0.0 to 100.0 based on:
        - Pacing alignment (comfortable: 100%, fast/slow: deductions)
        - Filler word density
        - Long pauses
        - Answer duration suitability
        """
        score = 100.0

        # 1. Pacing penalty
        if pace_label == "slow":
            score -= 20.0
        elif pace_label == "slightly fast":
            score -= 10.0
        elif pace_label == "fast":
            score -= 25.0

        # 2. Filler words penalty (deduct 3 points per filler per minute, capped at 35)
        filler_penalty = min(filler_wpm * 3.0, 35.0)
        score -= filler_penalty

        # 3. Long pauses penalty (deduct 5 points per pause > 2s, capped at 30)
        pause_penalty = min(long_pauses_count * 5.0, 30.0)
        score -= pause_penalty

        # 4. Duration penalty
        if duration_label == "too short":
            score -= 20.0
        elif duration_label == "too long":
            score -= 15.0

        return round(max(0.0, min(100.0, score)), 2)

    def generate_feedback(
        self,
        wpm: float,
        pace_label: str,
        duration_seconds: float,
        duration_label: str,
        total_pause_duration: float,
        long_pauses_count: int,
        filler_count: int,
        filler_wpm: float,
    ) -> List[Dict[str, str]]:
        """
        Generate constructive rule-based feedback on delivery pacing, pauses, duration, and fillers.
        """
        feedback: List[Dict[str, str]] = []

        # 1. Pace Feedback
        if pace_label == "slow":
            feedback.append({
                "category": "pace",
                "severity": "warning",
                "message": f"Speaking pace is {wpm} WPM (classified as slow).",
                "suggestion": "Try picking up the tempo slightly to around 100-150 WPM to keep responses lively and engaging.",
            })
        elif pace_label == "comfortable":
            feedback.append({
                "category": "pace",
                "severity": "positive",
                "message": f"Speaking pace is comfortable at {wpm} WPM.",
                "suggestion": "Great pacing! This rate enables clear articulation and effortless listener comprehension.",
            })
        elif pace_label == "slightly fast":
            feedback.append({
                "category": "pace",
                "severity": "info",
                "message": f"Speaking pace is {wpm} WPM (slightly fast).",
                "suggestion": "Your pace is slightly rapid; consider pausing briefly between key points to let critical ideas settle.",
            })
        else:  # fast
            feedback.append({
                "category": "pace",
                "severity": "warning",
                "message": f"Speaking pace is {wpm} WPM (classified as fast).",
                "suggestion": "Slow down your speech tempo to 100-150 WPM. Fast delivery can obscure technical nuances.",
            })

        # 2. Pause Feedback
        if long_pauses_count > 0:
            feedback.append({
                "category": "pauses",
                "severity": "warning",
                "message": f"Detected {long_pauses_count} prolonged pause(s) exceeding 2 seconds (total pause time: {total_pause_duration}s).",
                "suggestion": "If you need time to structure your thoughts, use transition phrases like 'That is an insightful question, let us consider the core architecture...' rather than silent dead-air.",
            })
        else:
            feedback.append({
                "category": "pauses",
                "severity": "positive",
                "message": f"Well-metered pauses without awkward silences (total pause time: {total_pause_duration}s).",
                "suggestion": "Good conversational flow with natural phrasing boundaries.",
            })

        # 3. Duration Feedback
        if duration_label == "too short":
            feedback.append({
                "category": "duration",
                "severity": "warning",
                "message": f"Answer duration was {duration_seconds:.1f}s, which is too short for a comprehensive response.",
                "suggestion": f"Aim for at least {self.min_acceptable_duration:.0f} seconds to thoroughly elaborate on trade-offs and mechanisms.",
            })
        elif duration_label == "too long":
            feedback.append({
                "category": "duration",
                "severity": "warning",
                "message": f"Answer duration was {duration_seconds:.1f}s, which exceeds the ideal length.",
                "suggestion": f"Keep technical answers under {self.max_acceptable_duration / 60:.1f} minutes to avoid rambling and retain the interviewer's focus.",
            })
        else:
            feedback.append({
                "category": "duration",
                "severity": "positive",
                "message": f"Answer duration is acceptable ({duration_seconds:.1f}s).",
                "suggestion": "Appropriate answer length for a technical interview response.",
            })

        # 4. Filler Words Feedback
        if filler_count == 0:
            feedback.append({
                "category": "fillers",
                "severity": "positive",
                "message": "Zero filler words detected.",
                "suggestion": "Superb verbal polish and delivery clarity.",
            })
        elif filler_wpm > 4.0:
            feedback.append({
                "category": "fillers",
                "severity": "warning",
                "message": f"High filler density: {filler_count} fillers detected ({filler_wpm} fillers/min).",
                "suggestion": "Practice replacing disfluencies like 'um' or 'like' with silent, deliberate pauses before speaking.",
            })
        else:
            feedback.append({
                "category": "fillers",
                "severity": "info",
                "message": f"Moderate filler word usage: {filler_count} detected ({filler_wpm} fillers/min).",
                "suggestion": "Minor disfluencies detected; continuing to replace them with brief pauses will enhance delivery.",
            })

        return feedback

    def compute_metrics(
        self,
        audio_duration: float,
        word_count: int,
        segments: List[Any],
        filler_word_count: int,
    ) -> Dict[str, Any]:
        """
        Compute full speech delivery metrics dictionary.

        Args:
            audio_duration: Total duration of audio in seconds.
            word_count: Total number of spoken words in transcript.
            segments: Timestamped segments from Whisper/faster-whisper.
            filler_word_count: Count of detected filler words/phrases.

        Returns:
            dict containing:
                - words_per_minute
                - pace_label
                - total_pause_duration
                - pause_count
                - long_pauses_count
                - long_pauses
                - filler_words_per_minute
                - answer_duration_label
                - speech_delivery_score
                - feedback
        """
        duration = max(float(audio_duration), 0.1)

        # 1. WPM & Pace Label
        wpm = self.calculate_wpm(word_count, duration)
        pace_label = self.calculate_pace_label(wpm)

        # 2. Duration Label
        duration_label = self.calculate_duration_label(duration)

        # 3. Pauses
        pause_data = self.calculate_pauses(segments)

        # 4. Fillers per minute
        filler_wpm = self.calculate_filler_wpm(filler_word_count, duration)

        # 5. Score
        score = self.calculate_delivery_score(
            wpm=wpm,
            pace_label=pace_label,
            duration_label=duration_label,
            filler_wpm=filler_wpm,
            long_pauses_count=pause_data["long_pauses_count"],
        )

        # 6. Feedback
        feedback = self.generate_feedback(
            wpm=wpm,
            pace_label=pace_label,
            duration_seconds=duration,
            duration_label=duration_label,
            total_pause_duration=pause_data["total_pause_duration"],
            long_pauses_count=pause_data["long_pauses_count"],
            filler_count=filler_word_count,
            filler_wpm=filler_wpm,
        )

        return {
            "words_per_minute": wpm,
            "pace_label": pace_label,
            "total_pause_duration": pause_data["total_pause_duration"],
            "pause_count": pause_data["pause_count"],
            "long_pauses_count": pause_data["long_pauses_count"],
            "long_pauses": pause_data["long_pauses"],
            "filler_words_per_minute": filler_wpm,
            "answer_duration_label": duration_label,
            "speech_delivery_score": score,
            "feedback": feedback,
        }


# ==============================================================================
# Adapter class maintaining backwards compatibility with SpeechNLPEngine
# ==============================================================================

class SpeechMetricsCalculator:
    """
    Adapter class delegating delivery calculations to SpeechMetricsService
    while maintaining the SpeechMetrics dataclass contract for SpeechNLPEngine.
    """

    def __init__(self, config: Optional[EngineConfig] = None):
        self.config = config or EngineConfig()
        self.service = SpeechMetricsService(
            min_acceptable_duration=30.0,
            max_acceptable_duration=180.0,
            long_pause_threshold=self.config.pause_threshold_seconds,
        )

    def compute_metrics(self, transcription: TranscriptionResult) -> SpeechMetrics:
        """Compute quantitative delivery metrics from transcription data."""
        text = transcription.transcript
        tokens = tokenize_words(text)
        total_words = len(tokens)
        duration = max(transcription.duration_seconds, 0.1)

        filler_count, filler_breakdown = detect_filler_words(
            text, self.config.filler_words
        )

        metrics = self.service.compute_metrics(
            audio_duration=duration,
            word_count=total_words,
            segments=transcription.segments,
            filler_word_count=filler_count,
        )

        total_pause_duration = metrics["total_pause_duration"]
        active_speech_time = max(duration - total_pause_duration, 0.1)
        articulation_rate = round((total_words / active_speech_time) * 60.0, 2)

        return SpeechMetrics(
            words_per_minute=metrics["words_per_minute"],
            total_words=total_words,
            duration_seconds=round(duration, 2),
            pause_count=metrics["pause_count"],
            total_pause_duration=total_pause_duration,
            filler_word_count=filler_count,
            filler_words_breakdown=filler_breakdown,
            articulation_rate=articulation_rate,
        )
