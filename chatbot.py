"""
chatbot.py - NLP & Information Retrieval Engine for the AI School Helpdesk Chatbot.

How it works (in simple terms):
1. Loads the editable JSON knowledge base (`knowledge_base.json`).
2. Cleans and normalizes the user's question (handles simple English, common Hindi/Hinglish
   words, and minor spelling mistakes using fuzzy token correction).
3. Checks privacy/safety rules first so sensitive personal data is never accepted or stored.
4. Handles friendly greetings, thanks, and farewells.
5. Uses TF-IDF (Term Frequency-Inverse Document Frequency) + Cosine Similarity (both word
   level and character n-gram level) together with sequence similarity to find the best
   matching FAQ without needing any paid API.
6. Optionally supports an OpenAI API key to polish responses strictly using the matched FAQ
   context (still works 100% offline without any API key).
"""

from __future__ import annotations

import json
import math
import re
from collections import Counter
from dataclasses import dataclass
from difflib import SequenceMatcher, get_close_matches
from pathlib import Path
from typing import Any


# Common Hindi / Hinglish / Devanagari words mapped to English equivalents
# so bilingual queries match the English knowledge base accurately.
HINGLISH_SYNONYMS: dict[str, str] = {
    # Greetings
    "namaste": "hello",
    "namaskar": "hello",
    "नमस्ते": "hello",
    "नमस्कार": "hello",
    # Timings & Days
    "samay": "timing",
    "waqt": "timing",
    "time": "timing",
    "timings": "timing",
    "kab": "when",
    "khulta": "open start",
    "band": "close end",
    "chhutti": "holiday break leave",
    "chutti": "holiday break leave",
    "छुट्टी": "holiday break",
    "shanivar": "saturday",
    "समय": "timing",
    # Seasons / Weather
    "sardi": "winter",
    "thand": "winter cold",
    "garmi": "summer",
    "barish": "rain weather",
    # Admissions
    "dakhila": "admission",
    "pravesh": "admission",
    "एडमिशन": "admission",
    "kagaz": "documents",
    "umar": "age",
    # Subjects & Study
    "vishay": "subjects",
    "padhai": "study curriculum subjects",
    "kitab": "books library",
    "pustakalaya": "library",
    "sikhate": "teach",
    # Facilities
    "suvidha": "facilities",
    "gaadi": "bus transport",
    "bas": "bus",
    "khel": "sports games",
    # Exams
    "pariksha": "exam examination",
    "परीक्षा": "exam examination",
    "ank": "marks",
    "nateeja": "result",
    # Fees
    "fees": "fee",
    "शुल्क": "fee",
    "फीस": "fee",
    "paisa": "fee",
    "jama": "pay payment",
    "kitni": "how much",
    "kitna": "how much",
    "कितनी": "how much",
    "कितना": "how much",
    "कब": "when",
    "कहाँ": "where",
    "कहां": "where",
    "क्या": "what",
    "प्रवेश": "admission",
    "विषय": "subjects",
    "सुविधा": "facilities",
    "पुस्तकालय": "library",
    "बस": "bus transport",
    "गणवेश": "uniform",
    "संपर्क": "contact",
    "अवकाश": "holiday",
    "गर्मी": "summer",
    "सर्दी": "winter",
    "बच्चे": "students",
    # Contact & General
    "kahan": "where location address",
    "pata": "address location",
    "sampark": "contact",
    "kapde": "uniform dress",
    "bachche": "students",
    "baare": "about",
    "skool": "school",
    "स्कूल": "school",
    "विद्यालय": "school",
    "vidyalaya": "school",
}

STOPWORDS = {
    "a", "an", "the", "is", "are", "was", "were", "am", "be", "been", "being",
    "do", "does", "did", "can", "could", "will", "would", "shall", "should",
    "may", "might", "have", "has", "had", "in", "on", "at", "by", "for", "of",
    "to", "from", "with", "into", "about", "and", "or", "if", "me", "my", "we",
    "our", "you", "your", "i", "it", "this", "that", "there", "please", "tell",
    "what", "when", "where", "who", "whom", "whose", "which", "why", "how",
    "ki", "ke", "ka", "ko", "se", "mein", "me", "hai", "hain", "ho", "aur", "kya",
    "की", "के", "का", "को", "से", "में", "है", "हैं", "हो", "और",
}

GREETING_PHRASES = {
    "hi", "hii", "hiii", "hello", "helo", "hey", "namaste", "namaskar",
    "good morning", "good afternoon", "good evening", "morning", "greetings",
    "hi there", "hello there", "kaise ho", "kya haal hai",
}

THANKS_PHRASES = {
    "thank you", "thanks", "thx", "thank u", "dhanyawad", "shukriya", "ty",
}

GOODBYE_PHRASES = {
    "bye", "goodbye", "see you", "alvida", "take care",
}

# Patterns indicating sensitive / confidential / private student information
SENSITIVE_PATTERNS = [
    r"\bpassword\b",
    r"\botp\b",
    r"\bpin\s*(code|number)?\b",
    r"\baadhaar?\b",
    r"\bpan\s*card\b",
    r"\bbank\s*(account|details)\b",
    r"\b(credit|debit)\s*card\b",
    r"\bcvv\b",
    r"\blogin\s*(id|credentials|details)\b",
    r"\broll\s*(no|number)\b",
    r"\bstudent\s*(marks|grades|result|record|address|phone)\s*(of|for)\b",
    r"\bprivate\s*(record|data|information)\b",
    r"\bpersonal\s*(details|record|phone|address)\b",
]


@dataclass
class ChatResponse:
    """Structured response returned by the chatbot engine."""

    answer: str
    category: str
    confidence: float
    matched_question: str | None = None
    is_fallback: bool = False
    is_sample_info: bool = False
    suggestions: list[str] | None = None


class TfidfIndex:
    """Pure-Python TF-IDF vectorizer and cosine similarity scorer.

    Supports both word n-grams and character n-grams without external C-extension DLLs,
    making it easy to understand for school projects and portable on locked-down PCs.
    """

    def __init__(self, mode: str = "word", ngram_range: tuple[int, int] = (1, 2)) -> None:
        self.mode = mode
        self.ngram_range = ngram_range
        self.idf: dict[str, float] = {}
        self.doc_vectors: list[dict[str, float]] = []

    def _extract_tokens(self, text: str) -> list[str]:
        tokens: list[str] = []
        min_n, max_n = self.ngram_range

        if self.mode == "word":
            words = text.split()
            for n in range(min_n, max_n + 1):
                for i in range(len(words) - n + 1):
                    tokens.append(" ".join(words[i : i + n]))
        else:
            # Character n-grams with word boundaries ('char_wb')
            for word in text.split():
                padded = f" {word} "
                for n in range(min_n, max_n + 1):
                    if len(padded) < n:
                        continue
                    for i in range(len(padded) - n + 1):
                        tokens.append(padded[i : i + n])
        return tokens

    def _to_tfidf_vector(self, text: str) -> dict[str, float]:
        counts = Counter(self._extract_tokens(text))
        vec: dict[str, float] = {}
        norm_sq = 0.0
        for term, tf in counts.items():
            idf_val = self.idf.get(term)
            if idf_val is None:
                continue
            weight = (1.0 + math.log(tf)) * idf_val
            vec[term] = weight
            norm_sq += weight * weight

        if norm_sq > 0.0:
            inv_norm = 1.0 / math.sqrt(norm_sq)
            for term in vec:
                vec[term] *= inv_norm
        return vec

    def fit(self, documents: list[str]) -> None:
        n_docs = len(documents)
        doc_freq: Counter[str] = Counter()
        for doc in documents:
            unique_terms = set(self._extract_tokens(doc))
            doc_freq.update(unique_terms)

        # Smoothed IDF formula matching standard TF-IDF implementations
        self.idf = {
            term: math.log((1.0 + n_docs) / (1.0 + df)) + 1.0
            for term, df in doc_freq.items()
        }
        self.doc_vectors = [self._to_tfidf_vector(doc) for doc in documents]

    def query_scores(self, query: str) -> list[float]:
        q_vec = self._to_tfidf_vector(query)
        if not q_vec:
            return [0.0] * len(self.doc_vectors)

        scores: list[float] = []
        for d_vec in self.doc_vectors:
            # Dot product of L2-normalized vectors equals cosine similarity
            score = sum(q_val * d_vec.get(term, 0.0) for term, q_val in q_vec.items())
            scores.append(score)
        return scores


class SchoolHelpdeskBot:
    """TF-IDF + fuzzy matching NLP chatbot backed by an editable JSON knowledge base."""

    def __init__(self, knowledge_path: str | Path) -> None:
        self.knowledge_path = Path(knowledge_path)
        self.metadata: dict[str, Any] = {}
        self.faqs: list[dict[str, Any]] = []
        self.categories: list[str] = []

        self.word_index: TfidfIndex | None = None
        self.char_index: TfidfIndex | None = None
        self.vocab: set[str] = set()
        self.faq_search_texts: list[str] = []

        self.reload_knowledge()

    def reload_knowledge(self) -> None:
        """Load FAQs from JSON and rebuild TF-IDF search matrices."""
        if not self.knowledge_path.exists():
            self.metadata = {}
            self.faqs = []
            self.categories = []
            return

        with open(self.knowledge_path, "r", encoding="utf-8") as f:
            data = json.load(f)

        self.metadata = data.get("metadata", {})
        self.faqs = data.get("faqs", [])

        seen_categories: list[str] = []
        for item in self.faqs:
            cat = item.get("category", "General school information")
            if cat not in seen_categories:
                seen_categories.append(cat)
        self.categories = seen_categories

        self._build_index()

    def _normalize_text(self, text: str) -> str:
        """Lowercase, clean punctuation, and translate common Hinglish/Hindi words."""
        cleaned = text.lower().strip()
        # Strip punctuation while preserving Unicode combining marks (e.g., Hindi matras)
        cleaned = re.sub(r"[!\"#$%&'()*+,\-./:;<=>?@\[\\\]^_`{|}~।]", " ", cleaned)
        tokens = cleaned.split()

        expanded_tokens: list[str] = []
        for token in tokens:
            if token in HINGLISH_SYNONYMS:
                expanded_tokens.extend(HINGLISH_SYNONYMS[token].split())
            elif token not in STOPWORDS:
                expanded_tokens.append(token)
        # Fallback to original tokens if everything was filtered as stopwords
        if not expanded_tokens:
            expanded_tokens = tokens
        return " ".join(expanded_tokens)

    def _build_index(self) -> None:
        """Build word-level and character-level TF-IDF matrices for all FAQs."""
        self.faq_search_texts = []
        self.vocab = set()

        for item in self.faqs:
            parts = [
                item.get("question", ""),
                " ".join(item.get("variations", [])),
                " ".join(item.get("keywords", [])),
                item.get("category", ""),
            ]
            combined = self._normalize_text(" ".join(parts))
            self.faq_search_texts.append(combined)
            self.vocab.update(w for w in combined.split() if len(w) >= 3)

        if not self.faq_search_texts:
            self.word_index = None
            self.char_index = None
            return

        self.word_index = TfidfIndex(mode="word", ngram_range=(1, 2))
        self.word_index.fit(self.faq_search_texts)

        self.char_index = TfidfIndex(mode="char_wb", ngram_range=(3, 5))
        self.char_index.fit(self.faq_search_texts)

    def _correct_typos(self, normalized_query: str) -> str:
        """Gently fix spelling mistakes against the FAQ vocabulary using SequenceMatcher."""
        if not self.vocab:
            return normalized_query

        corrected: list[str] = []
        for token in normalized_query.split():
            if token in self.vocab or len(token) < 5:
                corrected.append(token)
                continue
            cutoff = 0.84 if len(token) == 5 else 0.78
            matches = get_close_matches(token, self.vocab, n=1, cutoff=cutoff)
            corrected.append(matches[0] if matches else token)
        return " ".join(corrected)

    def _is_sensitive_query(self, raw_query: str) -> bool:
        """Return True if the user is asking about or sharing private/sensitive data."""
        lowered = raw_query.lower()
        for pattern in SENSITIVE_PATTERNS:
            if re.search(pattern, lowered):
                return True
        # Detect long digit strings such as Aadhaar (12 digits) or phone/card numbers
        if re.search(r"\b\d{10,16}\b", lowered):
            return True
        return False

    def _check_conversational_intent(self, raw_query: str) -> ChatResponse | None:
        """Handle greetings, thank-yous, and goodbyes naturally."""
        cleaned = re.sub(r"[^\w\s]", "", raw_query.lower()).strip()

        if not cleaned:
            return ChatResponse(
                answer="Please type a school-related question so I can help you!",
                category="Helpdesk Assistant",
                confidence=1.0,
            )

        # Match exact greeting or greeting at start of short message (e.g., "Hi there")
        if cleaned in GREETING_PHRASES or (
            len(cleaned.split()) <= 3
            and any(cleaned.startswith(g + " ") or cleaned == g for g in GREETING_PHRASES)
        ):
            school_name = self.metadata.get("school_name", "our school")
            return ChatResponse(
                answer=(
                    f"Hello! Welcome to the **{school_name}** AI Helpdesk. 😊\n\n"
                    "You can ask me about school timings, admissions, subjects, facilities, "
                    "exams, holidays, events, fees, or contact details."
                ),
                category="Greeting",
                confidence=1.0,
                suggestions=self.get_suggested_questions(limit=4),
            )

        if cleaned in THANKS_PHRASES or any(p in cleaned for p in ("thank you", "thanks", "dhanyawad", "shukriya")):
            if len(cleaned.split()) <= 5:
                return ChatResponse(
                    answer="You're welcome! Feel free to ask if you have any other school-related questions.",
                    category="Helpdesk Assistant",
                    confidence=1.0,
                )

        if cleaned in GOODBYE_PHRASES:
            return ChatResponse(
                answer="Goodbye! Have a great day ahead. Come back anytime you have a school question.",
                category="Helpdesk Assistant",
                confidence=1.0,
            )

        return None

    def get_suggested_questions(self, category: str = "All Categories", limit: int = 4) -> list[str]:
        """Return sample questions for quick buttons, optionally filtered by category."""
        pool = [
            item["question"]
            for item in self.faqs
            if category == "All Categories" or item.get("category") == category
        ]
        return pool[:limit]

    def get_faqs_by_category(self, category: str) -> list[dict[str, Any]]:
        """Return all FAQ entries belonging to a specific category."""
        if category == "All Categories":
            return self.faqs
        return [item for item in self.faqs if item.get("category") == category]

    def _sequence_match_score(self, query: str, faq: dict[str, Any]) -> float:
        """Compute best sequence similarity against an FAQ's question and variations."""
        candidates = [faq.get("question", "")] + faq.get("variations", [])
        best = 0.0
        for cand in candidates:
            norm_cand = self._normalize_text(cand)
            if not norm_cand:
                continue
            ratio = SequenceMatcher(None, query, norm_cand).ratio()
            if ratio > best:
                best = ratio
        return best

    def answer_question(
        self,
        user_query: str,
        category_filter: str = "All Categories",
        openai_api_key: str | None = None,
    ) -> ChatResponse:
        """Match a user question against the FAQ knowledge base and return a ChatResponse."""
        raw_query = (user_query or "").strip()

        # 1. Privacy & safety check first
        if self._is_sensitive_query(raw_query):
            return ChatResponse(
                answer=(
                    "For your **privacy and safety**, please do not share or request passwords, "
                    "OTPs, ID numbers, bank details, or private student records here. "
                    "This helpdesk only answers general school information questions. "
                    "For personal student records, please contact the school office directly."
                ),
                category="Privacy & Safety",
                confidence=1.0,
                is_fallback=False,
            )

        # 2. Conversational greeting / thanks / bye
        conv = self._check_conversational_intent(raw_query)
        if conv is not None:
            return conv

        if not self.faqs or self.word_index is None or self.char_index is None:
            return ChatResponse(
                answer=(
                    "The knowledge base is currently empty or could not be loaded. "
                    "Please check `knowledge_base.json`."
                ),
                category="System",
                confidence=0.0,
                is_fallback=True,
            )

        # 3. Normalize & typo-correct query
        norm_query = self._normalize_text(raw_query)
        corrected_query = self._correct_typos(norm_query)

        # 4. Compute TF-IDF cosine similarities (word + char n-grams)
        word_scores = self.word_index.query_scores(corrected_query)
        char_scores = self.char_index.query_scores(norm_query)

        # 5. Combine scores across candidate FAQs
        best_idx = -1
        best_score = 0.0
        scored_indices: list[tuple[int, float]] = []

        query_tokens = set(corrected_query.split())
        # Penalize queries where most meaningful words do not exist in the school domain
        if len(query_tokens) >= 3 and self.vocab:
            known_count = sum(1 for tok in query_tokens if tok in self.vocab)
            known_ratio = known_count / len(query_tokens)
            domain_multiplier = 1.0 if known_ratio >= 0.5 else max(0.35, known_ratio * 1.3)
        else:
            domain_multiplier = 1.0

        for idx, item in enumerate(self.faqs):
            if category_filter != "All Categories" and item.get("category") != category_filter:
                continue

            seq_score = self._sequence_match_score(corrected_query, item)

            # Keyword overlap boost for short queries (e.g., "bus?", "school fees", "uniform")
            keywords = set(self._normalize_text(" ".join(item.get("keywords", []))).split())
            kw_overlap = len(query_tokens & keywords) / max(len(query_tokens), 1)

            combined = (
                0.48 * float(word_scores[idx])
                + 0.27 * float(char_scores[idx])
                + 0.15 * seq_score
                + 0.10 * kw_overlap
            ) * domain_multiplier
            scored_indices.append((idx, combined))

            if combined > best_score:
                best_score = combined
                best_idx = idx

        # 6. Threshold check — never invent answers if confidence is too low
        confidence_threshold = 0.21
        if best_idx == -1 or best_score < confidence_threshold:
            office_info = self.metadata.get(
                "office_contact_fallback",
                "the school office during working hours",
            )
            # Provide top 3 closest questions as helpful clickable suggestions
            scored_indices.sort(key=lambda pair: pair[1], reverse=True)
            nearby = [self.faqs[i]["question"] for i, _ in scored_indices[:3]]
            return ChatResponse(
                answer=(
                    "I could not find this information in the current knowledge base. "
                    f"Please contact **{office_info}** for accurate details.\n\n"
                    "You can also try rephrasing your question or picking one of the suggested topics below."
                ),
                category="Not Available in Knowledge Base",
                confidence=round(float(best_score), 3),
                is_fallback=True,
                suggestions=nearby,
            )

        matched_faq = self.faqs[best_idx]
        answer_text = matched_faq.get("answer", "")

        # 7. Optional AI API polishing (strictly grounded in matched FAQ only)
        if openai_api_key:
            polished = self._polish_with_openai(
                user_query=raw_query,
                matched_faq=matched_faq,
                api_key=openai_api_key,
            )
            if polished:
                answer_text = polished

        is_sample = bool(self.metadata.get("is_sample_data", True))
        return ChatResponse(
            answer=answer_text,
            category=matched_faq.get("category", "General school information"),
            confidence=round(min(float(best_score) * 1.4, 0.99), 2),
            matched_question=matched_faq.get("question"),
            is_fallback=False,
            is_sample_info=is_sample,
        )

    def _polish_with_openai(
        self,
        user_query: str,
        matched_faq: dict[str, Any],
        api_key: str,
    ) -> str | None:
        """Optionally rephrase the matched FAQ answer in a friendly tone using OpenAI.

        Strictly forbids inventing any facts outside `matched_faq['answer']`.
        Falls back silently to the local answer if the API call fails.
        """
        try:
            from openai import OpenAI

            client = OpenAI(api_key=api_key)
            system_prompt = (
                "You are a polite school helpdesk assistant. Rewrite the provided FAQ answer "
                "clearly for the user's question. STRICT RULE: Use ONLY the facts in the FAQ "
                "answer below. Never invent dates, fees, policies, or contact details. Keep any "
                "[Sample Info] label intact."
            )
            user_prompt = (
                f"User question: {user_query}\n"
                f"Matched FAQ: {matched_faq.get('question')}\n"
                f"Verified FAQ Answer: {matched_faq.get('answer')}"
            )
            resp = client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                temperature=0.2,
                max_tokens=220,
            )
            content = resp.choices[0].message.content
            return content.strip() if content else None
        except Exception:
            return None
