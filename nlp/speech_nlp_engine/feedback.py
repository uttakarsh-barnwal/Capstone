"""
Rule-based feedback generation module providing actionable coaching tips.
"""

from typing import List, Optional, Tuple
from speech_nlp_engine.config import EngineConfig
from speech_nlp_engine.models import (
    SpeechMetrics,
    SemanticEvaluation,
    FeedbackItem,
)


class FeedbackGenerator:
    """
    Synthesizes rule-based feedback across speech delivery,
    content alignment, and keyword usage.
    """

    def __init__(self, config: Optional[EngineConfig] = None):
        self.config = config or EngineConfig()

    def generate_feedback(
        self,
        metrics: SpeechMetrics,
        evaluation: SemanticEvaluation,
        question_type: str = "technical",
    ) -> List[FeedbackItem]:
        """
        Generate feedback items assessing speech pacing, filler words,
        semantic depth, and keyword coverage.
        """
        feedback: List[FeedbackItem] = []

        # 1. Pacing & Delivery Feedback
        wpm = metrics.words_per_minute
        if wpm < self.config.min_wpm:
            feedback.append(
                FeedbackItem(
                    category="pacing",
                    severity="warning",
                    message=f"Pace is slightly slow at {wpm} WPM.",
                    suggestion=f"Aim for a natural conversation pace between {self.config.min_wpm:.0f} and {self.config.max_wpm:.0f} WPM.",
                )
            )
        elif wpm > self.config.max_wpm:
            feedback.append(
                FeedbackItem(
                    category="pacing",
                    severity="warning",
                    message=f"Pace is quite fast at {wpm} WPM.",
                    suggestion="Slow down slightly and articulate key technical terms clearly to ensure the interviewer can follow along.",
                )
            )
        else:
            feedback.append(
                FeedbackItem(
                    category="pacing",
                    severity="positive",
                    message=f"Pacing is well-controlled at {wpm} WPM.",
                    suggestion="Maintain this steady, confident conversational tempo.",
                )
            )

        # 2. Filler Words Feedback
        filler_count = metrics.filler_word_count
        if filler_count > 4:
            top_fillers = sorted(
                metrics.filler_words_breakdown.items(),
                key=lambda x: x[1],
                reverse=True,
            )
            breakdown_str = ", ".join(f"'{k}' ({v}x)" for k, v in top_fillers[:3])
            feedback.append(
                FeedbackItem(
                    category="fillers",
                    severity="warning",
                    message=f"Detected {filler_count} filler words ({breakdown_str}).",
                    suggestion="Replace fillers like 'um' or 'like' with brief, silent pauses to gather your thoughts before speaking.",
                )
            )
        elif filler_count > 0:
            feedback.append(
                FeedbackItem(
                    category="fillers",
                    severity="info",
                    message=f"Detected minimal filler words ({filler_count} occurrences).",
                    suggestion="Great job minimizing speech disfluencies.",
                )
            )
        else:
            feedback.append(
                FeedbackItem(
                    category="fillers",
                    severity="positive",
                    message="Zero filler words detected.",
                    suggestion="Excellent fluency and verbal polish.",
                )
            )

        # 3. Content Similarity Feedback
        sim = evaluation.similarity_score
        if sim >= 0.75:
            feedback.append(
                FeedbackItem(
                    category="content",
                    severity="positive",
                    message=f"Strong conceptual match with reference answer ({int(sim * 100)}%).",
                    suggestion="Your explanation closely targets the core principles expected.",
                )
            )
        elif sim >= 0.50:
            feedback.append(
                FeedbackItem(
                    category="content",
                    severity="info",
                    message=f"Moderate conceptual match ({int(sim * 100)}%).",
                    suggestion="Consider expanding on the theoretical foundation or giving concrete architecture examples.",
                )
            )
        else:
            feedback.append(
                FeedbackItem(
                    category="content",
                    severity="warning",
                    message=f"Low similarity to standard answer ({int(sim * 100)}%).",
                    suggestion="Ensure you directly address the question's premise and elaborate on the core technical mechanisms.",
                )
            )

        # 4. Keyword Coverage Feedback
        if evaluation.missing_keywords:
            missing_preview = ", ".join(f"'{k}'" for k in evaluation.missing_keywords[:4])
            feedback.append(
                FeedbackItem(
                    category="keywords",
                    severity="warning" if len(evaluation.missing_keywords) > 2 else "info",
                    message=f"Missed {len(evaluation.missing_keywords)} expected keywords: {missing_preview}.",
                    suggestion=f"Explicitly mention key domain terminology for {question_type} questions to demonstrate depth of experience.",
                )
            )
        else:
            feedback.append(
                FeedbackItem(
                    category="keywords",
                    severity="positive",
                    message="All expected keywords were covered in your response.",
                    suggestion="Comprehensive technical vocabulary demonstrated.",
                )
            )

        return feedback

    def generate_strengths_and_improvements(
        self,
        relevance_score: float,
        keyword_score: float,
        clarity_score: float,
        speech_delivery_score: float,
        wpm: float,
        pace_label: str,
        filler_count: int,
        long_pause_count: int,
        matched_keywords: List[str],
        missing_keywords: List[str],
        question_type: str = "technical",
    ) -> Tuple[List[str], List[str]]:
        """
        Synthesize candidate performance into distinct strengths and improvements.
        """
        strengths: List[str] = []
        improvements: List[str] = []

        # 1. Relevance
        if relevance_score >= 75.0:
            strengths.append(
                f"Strong conceptual relevance ({relevance_score:.1f}%): Response aligns closely with the reference benchmark."
            )
        elif relevance_score < 50.0:
            improvements.append(
                f"Low relevance score ({relevance_score:.1f}%): Focus directly on the fundamental principles of the question."
            )
        else:
            improvements.append(
                f"Moderate relevance ({relevance_score:.1f}%): Elaborate further with concrete architectural examples."
            )

        # 2. Keyword Coverage
        if not missing_keywords:
            strengths.append("Exceptional vocabulary: Covered 100% of expected domain keywords.")
        elif keyword_score >= 70.0:
            strengths.append(
                f"Good domain coverage ({keyword_score:.1f}%): Successfully incorporated key concepts ({', '.join(matched_keywords[:3])})."
            )
            missing_sample = ", ".join(f"'{k}'" for k in missing_keywords[:3])
            improvements.append(f"Consider also addressing {missing_sample} to demonstrate deeper domain mastery.")
        else:
            missing_sample = ", ".join(f"'{k}'" for k in missing_keywords[:3])
            improvements.append(
                f"Limited keyword coverage ({keyword_score:.1f}%): Explicitly incorporate key terminology like {missing_sample}."
            )

        # 3. Pacing & Delivery
        if pace_label == "comfortable":
            strengths.append(f"Ideal speaking pace ({wpm:.1f} WPM): Maintained a natural, easy-to-follow conversational cadence.")
        elif pace_label == "slow":
            improvements.append(f"Pace was slow ({wpm:.1f} WPM): Increase speaking rate towards 100-150 WPM to maintain interviewer engagement.")
        elif pace_label == "slightly fast":
            improvements.append(f"Pace was slightly fast ({wpm:.1f} WPM): Add intentional brief pauses between key points.")
        else:  # fast
            improvements.append(f"Pace was fast ({wpm:.1f} WPM): Slow down to 100-150 WPM so complex technical details are easy to absorb.")

        # 4. Fillers & Disfluencies
        if filler_count == 0:
            strengths.append("Polished verbal delivery: Zero filler words detected.")
        elif filler_count <= 2:
            strengths.append(f"Controlled verbal delivery with minimal disfluencies ({filler_count} filler(s)).")
        else:
            improvements.append(f"High filler frequency ({filler_count} detected): Replace fillers like 'um' or 'like' with silent pauses.")

        # 5. Pauses
        if long_pause_count > 0:
            improvements.append(f"Detected {long_pause_count} long pause(s) (>2s): Use transitional bridging phrases to structure thoughts without prolonged silence.")

        # 6. Clarity
        if clarity_score >= 80.0:
            strengths.append(f"High verbal clarity ({clarity_score:.1f}%): Sentences were well-structured and direct.")
        elif clarity_score < 60.0:
            improvements.append(f"Clarity score ({clarity_score:.1f}%): Organize your response into concise sentences and avoid repetitive phrasing.")

        return strengths, improvements
