"""
Semantic analysis, lemmatized keyword coverage, and answer evaluation service.
"""

import os
import re
from typing import Dict, List, Optional, Tuple, Any, Set

from speech_nlp_engine.config import EngineConfig
from speech_nlp_engine.exceptions import ModelLoadError, EvaluationError
from speech_nlp_engine.models import SemanticEvaluation
from speech_nlp_engine.text_processing import (
    TextProcessingService,
    tokenize_words,
    normalize_text,
)


DEFAULT_SYNONYM_DICT: Dict[str, List[str]] = {
    "database": ["db", "datastore", "rdbms", "sql", "nosql", "tables", "postgres", "postgresql", "mysql", "mongodb", "redis", "dynamodb"],
    "fast": ["quick", "rapid", "performant", "high-speed", "speedy"],
    "solve": ["resolve", "fix", "address", "remedy", "troubleshoot"],
    "issue": ["problem", "bug", "error", "defect", "glitch", "disagreement"],
    "collaborate": ["cooperate", "teamwork", "coordinate", "partner"],
    "build": ["develop", "create", "construct", "engineer", "implement"],
    "deploy": ["release", "publish", "ship", "rollout", "deliver"],
    "improve": ["optimize", "enhance", "upgrade", "boost", "refactor"],
    "concurrency": ["parallelism", "multithreading", "concurrent", "threads", "thread counts", "worker threads"],
    "memory": ["ram", "storage", "memory space", "heap", "stack"],
    "process": ["task", "program", "job"],
    "scalable": ["scalability", "distributed", "horizontal scaling", "load balancing"],
    "consensus": ["agreement", "alignment", "accord", "compromise"],
    "trade-offs": ["compromises", "pros and cons", "alternatives", "tradeoffs"],
    "async": ["asynchronous", "asyncpg", "asyncio", "non-blocking", "event loop", "coroutine", "concurrent"],
    "asynchronous": ["async", "non-blocking", "event loop", "concurrent", "coroutine"],
    "synchronous": ["sync", "blocking", "single-threaded", "sequential"],
    "i/o": ["io", "input/output", "input output", "calls", "read", "write", "socket", "network"],
    "io": ["i/o", "input/output", "input output", "calls", "read", "write", "socket", "network"],
    "pooling": ["pool", "connection pool", "pooled", "pools", "sizing"],
    "high-load": ["load", "traffic", "throughput", "pressure", "high load"],
    "connection": ["connections", "connect", "pool", "session", "socket"],
}


class AnswerEvaluationService:
    """
    Evaluates interview answers across semantic relevance, keyword coverage, and clarity:
    - Uses sentence-transformers (all-MiniLM-L6-v2) loaded once and reused.
    - Uses scikit-learn cosine similarity for relevance scoring (0-100).
    - Performs lemmatized keyword matching with a configurable synonym dictionary.
    - Computes a clarity score (0-100) using word count, fillers, repetitions, and sentence structure.
    - Generates actionable rule-based qualitative feedback.
    """

    # Class-level cache to ensure SentenceTransformer model is loaded only once
    _model_cache: Dict[str, Any] = {}

    def __init__(
        self,
        model_name: str = "all-MiniLM-L6-v2",
        device: str = "cpu",
        synonyms: Optional[Dict[str, List[str]]] = None,
    ):
        self.model_name = model_name
        self.device = device
        self.synonyms = dict(DEFAULT_SYNONYM_DICT)
        if synonyms:
            for k, v in synonyms.items():
                self.synonyms[k.lower()] = [item.lower() for item in v]

        self.text_service = TextProcessingService()

    @classmethod
    def clear_model_cache(cls) -> None:
        """Clear cached model instances (useful for testing)."""
        cls._model_cache.clear()

    def get_model(self) -> Any:
        """
        Retrieve or load the SentenceTransformer embedding model once.
        """
        cache_key = f"{self.model_name}_{self.device}"
        if cache_key in self._model_cache:
            return self._model_cache[cache_key]

        try:
            from sentence_transformers import SentenceTransformer  # type: ignore
            model = SentenceTransformer(self.model_name, device=self.device)
            self._model_cache[cache_key] = model
            return model
        except ImportError:
            return None
        except Exception as e:
            raise ModelLoadError(
                f"Failed to load sentence-transformers model '{self.model_name}': {str(e)}"
            ) from e

    def compute_relevance_score(self, candidate_answer: str, reference_answer: str) -> float:
        """
        Compute semantic relevance score from 0 to 100 comparing candidate answer
        to reference answer using sentence-transformers and scikit-learn cosine_similarity.
        """
        if not candidate_answer or not candidate_answer.strip():
            return 0.0
        if not reference_answer or not reference_answer.strip():
            return 0.0

        model = self.get_model()

        if model is not None:
            try:
                import numpy as np  # type: ignore
                from sklearn.metrics.pairwise import cosine_similarity  # type: ignore

                embeddings = model.encode([candidate_answer, reference_answer])
                emb_cand = np.array(embeddings[0]).reshape(1, -1)
                emb_ref = np.array(embeddings[1]).reshape(1, -1)

                sim = cosine_similarity(emb_cand, emb_ref)[0][0]
                # Clamp similarity between 0.0 and 1.0, scale to 0-100
                relevance = max(0.0, min(1.0, float(sim))) * 100.0
                return round(relevance, 2)
            except Exception as e:
                raise EvaluationError(f"Cosine similarity computation failed: {str(e)}") from e

        # Fallback lexical Jaccard similarity scaled to 0-100 when model is not available
        tokens_a = set(tokenize_words(candidate_answer))
        tokens_b = set(tokenize_words(reference_answer))
        if not tokens_a or not tokens_b:
            return 0.0
        intersection = tokens_a.intersection(tokens_b)
        union = tokens_a.union(tokens_b)
        jaccard = len(intersection) / len(union) if union else 0.0
        return round(min(1.0, jaccard * 1.5) * 100.0, 2)

    def match_keywords_with_lemmas_and_synonyms(
        self,
        candidate_text: str,
        expected_keywords: List[str],
    ) -> Tuple[List[str], List[str], float]:
        """
        Match expected keywords against candidate transcript using:
        1. Exact string / word boundary match.
        2. Lemmatized token comparison.
        3. Configurable synonym dictionary lookup.

        Returns:
            matched_keywords (list[str])
            missing_keywords (list[str])
            keyword_score (float, 0-100)
        """
        if not expected_keywords:
            return [], [], 100.0

        normalized_cand = " " + normalize_text(candidate_text) + " "
        cand_tokens = self.text_service.tokenize_words_only(candidate_text.lower())
        cand_lemmas = set(self.text_service.lemmatize(cand_tokens))
        cand_tokens_set = set(cand_tokens)

        matched: List[str] = []
        missing: List[str] = []

        for kw in expected_keywords:
            kw_clean = normalize_text(kw)
            kw_tokens = self.text_service.tokenize_words_only(kw_clean.lower())
            is_matched = False

            # 1. Exact regex phrase match in candidate text
            pattern = r"\b" + re.escape(kw_clean) + r"\b"
            if re.search(pattern, normalized_cand):
                is_matched = True

            # 2. Lemmatized matching (single-word or multi-word lemma match)
            if not is_matched and kw_tokens:
                kw_lemmas = self.text_service.lemmatize(kw_tokens)
                if len(kw_lemmas) == 1:
                    if kw_lemmas[0] in cand_lemmas:
                        is_matched = True
                else:
                    # Multi-word lemma phrase
                    if all(lemma in cand_lemmas for lemma in kw_lemmas):
                        is_matched = True

            # 3. Synonym matching
            if not is_matched:
                kw_lower = kw_clean.lower()
                synonym_candidates = self.synonyms.get(kw_lower, [])
                for syn in synonym_candidates:
                    syn_clean = normalize_text(syn)
                    syn_pattern = r"\b" + re.escape(syn_clean) + r"\b"
                    if re.search(syn_pattern, normalized_cand):
                        is_matched = True
                        break
                    syn_lemmas = self.text_service.lemmatize([syn_clean])
                    if syn_lemmas and syn_lemmas[0] in cand_lemmas:
                        is_matched = True
                        break

            if is_matched:
                matched.append(kw)
            else:
                missing.append(kw)

        coverage = (len(matched) / len(expected_keywords)) * 100.0
        return matched, missing, round(coverage, 2)

    def compute_clarity_score(
        self,
        candidate_answer: str,
        word_count: Optional[int] = None,
        filler_count: Optional[int] = None,
        repetitions_count: Optional[int] = None,
        sentence_count: Optional[int] = None,
    ) -> float:
        """
        Compute verbal clarity score (0 to 100) incorporating:
        - Response length
        - Filler word occurrences
        - Stutters and repeated phrases
        - Sentence structure / run-on sentence penalties
        """
        if not candidate_answer or not candidate_answer.strip():
            return 0.0

        # Auto-compute text metrics if not supplied
        if word_count is None or filler_count is None or repetitions_count is None or sentence_count is None:
            analysis = self.text_service.process_transcript(candidate_answer)
            word_count = analysis["word_count"]
            filler_count = analysis["filler_word_count"]
            rep_words = sum(analysis["repeated_words"].values())
            rep_phrases = sum(analysis["repeated_phrases"].values())
            repetitions_count = rep_words + rep_phrases
            sentence_count = analysis["sentence_count"]

        score = 100.0

        # 1. Answer length checks
        if word_count < 20:
            score -= 25.0  # Too brief to provide meaningful explanation
        elif word_count < 40:
            score -= 15.0  # Slightly brief
        elif word_count > 350:
            score -= 10.0  # Excessively verbose/rambling

        # 2. Filler words penalty (-2 points per filler, capped at 25)
        filler_penalty = min(filler_count * 2.0, 25.0)
        score -= filler_penalty

        # 3. Repetitions penalty (-5 points per repeat, capped at 20)
        rep_penalty = min(repetitions_count * 5.0, 20.0)
        score -= rep_penalty

        # 4. Sentence structure
        avg_wps = word_count / max(sentence_count, 1)
        if avg_wps > 35.0:
            score -= 10.0  # Run-on sentences
        elif sentence_count == 0 and word_count > 0:
            score -= 10.0  # Punctuation/structure missing

        return round(max(0.0, min(100.0, score)), 2)

    def generate_evaluation_feedback(
        self,
        relevance_score: float,
        keyword_score: float,
        clarity_score: float,
        matched_keywords: List[str],
        missing_keywords: List[str],
        question_type: str = "technical",
    ) -> List[str]:
        """
        Generate rule-based qualitative evaluation feedback based on computed scores.
        """
        feedback: List[str] = []

        # 1. Relevance feedback
        if relevance_score >= 80.0:
            feedback.append(
                f"Excellent conceptual relevance ({relevance_score:.1f}%). The answer aligns strongly with standard industry benchmarks."
            )
        elif relevance_score >= 55.0:
            feedback.append(
                f"Moderate relevance ({relevance_score:.1f}%). The core thesis is relevant, but further technical depth and concrete trade-offs are recommended."
            )
        else:
            feedback.append(
                f"Low conceptual relevance ({relevance_score:.1f}%). The response deviates from the core principles expected for this {question_type} question."
            )

        # 2. Keyword coverage feedback
        if not missing_keywords:
            feedback.append("Comprehensive terminology: all expected domain keywords were successfully covered.")
        elif keyword_score >= 70.0:
            missing_sample = ", ".join(f"'{k}'" for k in missing_keywords[:3])
            feedback.append(
                f"Good keyword coverage ({keyword_score:.1f}%). Consider also addressing {missing_sample} to reinforce technical mastery."
            )
        else:
            missing_sample = ", ".join(f"'{k}'" for k in missing_keywords[:4])
            feedback.append(
                f"Limited keyword coverage ({keyword_score:.1f}%). Missing key terms: {missing_sample}. Explicitly name these concepts."
            )

        # 3. Clarity feedback
        if clarity_score >= 85.0:
            feedback.append("Strong verbal clarity: response structure is coherent and free of excessive disfluencies.")
        elif clarity_score >= 60.0:
            feedback.append("Acceptable clarity: consider reducing conversational fillers and organizing thoughts into concise sentences.")
        else:
            feedback.append("Clarity could be improved: watch out for repeated phrases, brief answers, or high filler density.")

        return feedback

    def evaluate_answer(
        self,
        question: str,
        candidate_answer: str,
        reference_answer: str,
        expected_keywords: List[str],
        question_type: str = "technical",
    ) -> Dict[str, Any]:
        """
        Full answer evaluation pipeline.

        Returns:
            dict containing:
                - relevance_score (float, 0-100)
                - keyword_score (float, 0-100)
                - clarity_score (float, 0-100)
                - matched_keywords (list[str])
                - missing_keywords (list[str])
                - evaluation_feedback (list[str])
        """
        # 1. Relevance score (sentence-transformers + scikit-learn cosine similarity)
        relevance_score = self.compute_relevance_score(candidate_answer, reference_answer)

        # 2. Lemmatized + synonym keyword matching
        matched_kw, missing_kw, keyword_score = self.match_keywords_with_lemmas_and_synonyms(
            candidate_answer, expected_keywords
        )

        # 3. Clarity score
        clarity_score = self.compute_clarity_score(candidate_answer)

        # 4. Qualitative rule-based feedback
        feedback = self.generate_evaluation_feedback(
            relevance_score=relevance_score,
            keyword_score=keyword_score,
            clarity_score=clarity_score,
            matched_keywords=matched_kw,
            missing_keywords=missing_kw,
            question_type=question_type,
        )

        return {
            "relevance_score": relevance_score,
            "keyword_score": keyword_score,
            "clarity_score": clarity_score,
            "matched_keywords": matched_kw,
            "missing_keywords": missing_kw,
            "evaluation_feedback": feedback,
        }


# ==============================================================================
# Adapter class maintaining compatibility with existing SpeechNLPEngine
# ==============================================================================

class AnswerEvaluator:
    """
    Adapter class maintaining compatibility with SpeechNLPEngine.
    """

    def __init__(self, config: Optional[EngineConfig] = None):
        self.config = config or EngineConfig()
        self.service = AnswerEvaluationService(
            model_name=self.config.embedding_model_name,
            device=self.config.embedding_device,
        )

    def load_model(self) -> Any:
        return self.service.get_model()

    def evaluate_answer(
        self,
        transcript: str,
        question: str,
        reference_answer: str,
        expected_keywords: List[str],
        question_type: str = "technical",
    ) -> SemanticEvaluation:
        """Evaluate candidate transcript and return SemanticEvaluation dataclass."""
        result = self.service.evaluate_answer(
            question=question,
            candidate_answer=transcript,
            reference_answer=reference_answer,
            expected_keywords=expected_keywords,
            question_type=question_type,
        )

        # Normalized similarity to 0.0 - 1.0 fraction for SemanticEvaluation dataclass
        sim_frac = round(result["relevance_score"] / 100.0, 3)
        cov_frac = round(result["keyword_score"] / 100.0, 3)
        relevancy_frac = sim_frac

        return SemanticEvaluation(
            similarity_score=sim_frac,
            keyword_coverage_score=cov_frac,
            matched_keywords=result["matched_keywords"],
            missing_keywords=result["missing_keywords"],
            relevancy_score=relevancy_frac,
        )
