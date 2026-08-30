"""
Text normalization, tokenization, linguistic utilities, and TextProcessingService.
"""

import re
from collections import Counter
from typing import Dict, List, Optional, Set, Tuple, Any

DEFAULT_FILLER_WORDS = [
    "um", "uh", "hmm", "like", "actually", "basically", "you know", "sort of", "kind of"
]


class TextProcessingService:
    """
    Analyzes raw speech-to-text transcripts:
    - Normalizes and creates cleaned transcripts while preserving technical terms.
    - Counts words, sentences, and average words per sentence.
    - Detects specified filler words and multi-word filler phrases.
    - Detects immediately repeated words and consecutive repeated phrases.
    - Integrates spaCy or NLTK for tokenization and lemmatization with robust fallback.
    """

    def __init__(
        self,
        filler_words: Optional[List[str]] = None,
        use_spacy: bool = True,
        use_nltk: bool = True,
    ):
        self.filler_words = list(filler_words or DEFAULT_FILLER_WORDS)
        self._spacy_nlp = None
        self._nltk_lemmatizer = None

        # Attempt initializing spaCy if available
        if use_spacy:
            try:
                import spacy  # type: ignore
                try:
                    self._spacy_nlp = spacy.load("en_core_web_sm")
                except Exception:
                    self._spacy_nlp = spacy.blank("en")
            except ImportError:
                self._spacy_nlp = None

        # Attempt initializing NLTK if available and spaCy not initialized
        if use_nltk and self._spacy_nlp is None:
            try:
                import nltk  # type: ignore
                from nltk.stem import WordNetLemmatizer  # type: ignore
                self._nltk_lemmatizer = WordNetLemmatizer()
            except (ImportError, Exception):
                self._nltk_lemmatizer = None

    def tokenize(self, text: str) -> List[str]:
        """
        Tokenize text using spaCy, NLTK, or regex fallback.
        Preserves technical terms such as C++, O(N), B-Tree, TCP/IP, and hyphenated terms.
        """
        if not text:
            return []

        if self._spacy_nlp is not None:
            try:
                doc = self._spacy_nlp(text)
                return [token.text for token in doc if not token.is_space]
            except Exception:
                pass

        # Regex fallback preserving technical terms and punctuation
        pattern = r"\b[A-Za-z0-9]+(?:[-_'][A-Za-z0-9]+)*\b|C\+\+|O\([A-Za-z0-9\s+-]+\)|[^\w\s]"
        tokens = re.findall(pattern, text)
        return [t.strip() for t in tokens if t.strip()]

    def tokenize_words_only(self, text: str) -> List[str]:
        """Extract alphanumeric words while preserving intra-word hyphens/apostrophes and terms like C++."""
        if not text:
            return []
        pattern = r"C\+\+|O\([A-Za-z0-9\s+-]+\)|\b[A-Za-z0-9]+(?:[-_'][A-Za-z0-9]+)*\b"
        return re.findall(pattern, text)

    def lemmatize(self, words: List[str]) -> List[str]:
        """
        Lemmatize tokens using spaCy, NLTK, or fallback.
        """
        if not words:
            return []

        if self._spacy_nlp is not None:
            try:
                doc = self._spacy_nlp(" ".join(words))
                return [token.lemma_ for token in doc if not token.is_space]
            except Exception:
                pass

        if self._nltk_lemmatizer is not None:
            try:
                return [self._nltk_lemmatizer.lemmatize(w.lower()) for w in words]
            except Exception:
                pass

        # Rule-based morphological fallback for English roots when NLP libraries are absent
        lemmas = []
        for word in words:
            w = word.lower()
            if len(w) <= 3:
                lemmas.append(w)
                continue
            if w.endswith("ies") and len(w) > 4:
                w = w[:-3] + "y"
            elif w.endswith(("sses", "shes", "ches", "xes")):
                w = w[:-2]
            elif w.endswith("s") and not w.endswith("ss") and len(w) > 3:
                w = w[:-1]

            if w.endswith("ing") and len(w) > 5:
                w = w[:-3]
            elif w.endswith("ed") and len(w) > 4:
                w = w[:-2] if not w.endswith("eed") else w

            if w.endswith("e") and len(w) > 4:
                w = w[:-1]

            lemmas.append(w)

        return lemmas

    def split_into_sentences(self, text: str) -> List[str]:
        """Split text into sentences using spaCy, NLTK, or punctuation regex."""
        if not text or not text.strip():
            return []

        if self._spacy_nlp is not None:
            try:
                doc = self._spacy_nlp(text)
                sentences = [sent.text.strip() for sent in doc.sents if sent.text.strip()]
                if sentences:
                    return sentences
            except Exception:
                pass

        # Regex sentence boundary splitter
        sentences = re.split(r"(?<=[.!?])\s+", text.strip())
        sentences = [s.strip() for s in sentences if s.strip()]
        return sentences if sentences else [text.strip()]

    def detect_fillers(self, text: str) -> Tuple[int, Dict[str, int]]:
        """
        Detect occurrences of configured filler words and multi-word phrases.
        Returns total count and frequency dictionary.
        """
        if not text:
            return 0, {}

        # Normalize text for matching
        normalized = " " + text.lower().replace("\n", " ") + " "
        normalized = re.sub(r"[^\w\s\'-]", " ", normalized)
        normalized = re.sub(r"\s+", " ", normalized)

        found: Dict[str, int] = {}
        total_count = 0

        # Sort fillers by length descending so longer phrases match before subwords
        sorted_fillers = sorted(self.filler_words, key=lambda f: len(f.split()), reverse=True)

        working_text = normalized
        for filler in sorted_fillers:
            clean_filler = filler.strip().lower()
            pattern = r"(?<!\w)" + re.escape(clean_filler) + r"(?!\w)"
            matches = re.findall(pattern, working_text)
            count = len(matches)
            if count > 0:
                found[clean_filler] = count
                total_count += count
                # Blank out matched filler so it doesn't double-count in smaller substrings
                working_text = re.sub(pattern, " ", working_text)

        return total_count, found

    def detect_repeated_words(self, text: str) -> Dict[str, int]:
        """
        Detect immediate consecutive repeated words (e.g. 'the the', 'we we').
        Returns dictionary of word -> frequency of repetition.
        """
        words = self.tokenize_words_only(text.lower())
        repetitions: Dict[str, int] = {}

        for i in range(len(words) - 1):
            w1 = words[i]
            w2 = words[i + 1]
            if w1 == w2 and len(w1) > 0:
                repetitions[w1] = repetitions.get(w1, 0) + 1

        return repetitions

    def detect_repeated_phrases(self, text: str, max_phrase_length: int = 4) -> Dict[str, int]:
        """
        Detect immediately consecutive repeated multi-word phrases (e.g. 'I think that I think that').
        """
        words = self.tokenize_words_only(text.lower())
        phrase_repeats: Dict[str, int] = {}
        n_words = len(words)

        for n in range(2, max_phrase_length + 1):
            i = 0
            while i <= n_words - 2 * n:
                phrase1 = " ".join(words[i : i + n])
                phrase2 = " ".join(words[i + n : i + 2 * n])
                if phrase1 == phrase2:
                    phrase_repeats[phrase1] = phrase_repeats.get(phrase1, 0) + 1
                    i += 2 * n
                else:
                    i += 1

        return phrase_repeats

    def clean_transcript(self, text: str) -> str:
        """
        Generate cleaned transcript suitable for downstream semantic analysis:
        - Removes detected filler words/phrases.
        - Collapses immediate repeated stutter words ('we we' -> 'we').
        - Cleans up orphaned punctuation resulting from filler removal.
        - Preserves technical terms intact (e.g., C++, O(log N), B-Tree, TCP/IP).
        """
        if not text:
            return ""

        cleaned = text

        # 1. Remove filler phrases and words (sorted by length descending)
        sorted_fillers = sorted(self.filler_words, key=lambda f: len(f.split()), reverse=True)
        for filler in sorted_fillers:
            clean_f = re.escape(filler.strip())
            # Match filler surrounded by word boundaries, optional preceding or following comma
            pattern = rf"\b{clean_f}\b[,;]?"
            cleaned = re.sub(pattern, " ", cleaned, flags=re.IGNORECASE)

        # 2. Collapse immediate repeated words (e.g., 'we we' -> 'we')
        # Matches word boundaries followed by identical word
        cleaned = re.sub(
            r"\b([A-Za-z0-9]+(?:[-_'][A-Za-z0-9]+)*)\s+\1\b",
            r"\1",
            cleaned,
            flags=re.IGNORECASE,
        )

        # 3. Clean up orphaned punctuation (e.g. multiple commas, leading commas, dangling punctuation)
        cleaned = re.sub(r",\s*,+", ", ", cleaned)
        cleaned = re.sub(r"\s+([,.?!])", r"\1", cleaned)
        cleaned = re.sub(r"^[,\s.?!]+", "", cleaned)

        # 4. Normalize spaces
        cleaned = re.sub(r"\s+", " ", cleaned).strip()
        return cleaned

    def process_transcript(self, raw_transcript: str) -> Dict[str, Any]:
        """
        Analyze a raw speech-to-text transcript.

        Args:
            raw_transcript (str): Exact output from Whisper / faster-whisper.

        Returns:
            dict containing:
                - raw_transcript
                - cleaned_transcript
                - word_count
                - sentence_count
                - average_words_per_sentence
                - filler_word_count
                - filler_words_found
                - repeated_words
                - repeated_phrases
        """
        raw = raw_transcript if raw_transcript is not None else ""

        # 1. Cleaned transcript
        cleaned = self.clean_transcript(raw)

        # 2. Word count
        words = self.tokenize_words_only(raw)
        word_count = len(words)

        # 3. Sentence count
        sentences = self.split_into_sentences(raw)
        sentence_count = len(sentences) if word_count > 0 else 0

        # 4. Average words per sentence
        if sentence_count > 0 and word_count > 0:
            avg_wps = round(word_count / sentence_count, 2)
        else:
            avg_wps = 0.0

        # 5. Fillers
        filler_count, fillers_found = self.detect_fillers(raw)

        # 6. Repetitions
        repeated_words = self.detect_repeated_words(raw)
        repeated_phrases = self.detect_repeated_phrases(raw)

        return {
            "raw_transcript": raw,
            "cleaned_transcript": cleaned,
            "word_count": word_count,
            "sentence_count": sentence_count,
            "average_words_per_sentence": avg_wps,
            "filler_word_count": filler_count,
            "filler_words_found": fillers_found,
            "repeated_words": repeated_words,
            "repeated_phrases": repeated_phrases,
        }


# ==============================================================================
# Helper standalone functions for backwards compatibility across speech_nlp_engine
# ==============================================================================

def normalize_text(text: str) -> str:
    """Normalize text: convert to lowercase, strip trailing spaces, remove extraneous punctuation."""
    if not text:
        return ""
    cleaned = text.lower().replace("\n", " ").replace("\t", " ")
    cleaned = re.sub(r"[^\w\s\'-]", " ", cleaned)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return cleaned


def tokenize_words(text: str) -> List[str]:
    """Tokenize normalized text into words."""
    normalized = normalize_text(text)
    if not normalized:
        return []
    tokens = re.findall(r"\b[\w'-]+\b", normalized)
    return tokens


def split_sentences(text: str) -> List[str]:
    """Split text into sentences using regex boundary matching."""
    if not text:
        return []
    sentences = re.split(r"(?<=[.!?])\s+", text.strip())
    return [s.strip() for s in sentences if s.strip()]


def detect_filler_words(text: str, filler_list: List[str]) -> Tuple[int, dict]:
    """Detect occurrences of filler words or phrases in the given text."""
    service = TextProcessingService(filler_words=filler_list)
    return service.detect_fillers(text)


def match_keywords(text: str, expected_keywords: List[str]) -> Tuple[List[str], List[str]]:
    """Check which expected keywords exist in the transcribed text."""
    normalized = normalize_text(text)
    matched = []
    missing = []

    for kw in expected_keywords:
        clean_kw = normalize_text(kw)
        pattern = r"\b" + re.escape(clean_kw) + r"\b"
        if re.search(pattern, normalized):
            matched.append(kw)
        else:
            missing.append(kw)

    return matched, missing
