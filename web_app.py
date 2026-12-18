
from flask import Flask, render_template, request, jsonify
from pathlib import Path
from difflib import SequenceMatcher
from google import genai
from google.genai import types
import json
import os
import random
import re

app = Flask(__name__)

BASE_DIR = Path(__file__).resolve().parent
KNOWLEDGE_FILE = BASE_DIR / "knowledge_base.json"

# Set these in Render -> Environment.
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.8-flash").strip()

OFFICIAL_WEBSITE = "https://dpshapur.edu.in/"

FALLBACK_ANSWER = (
    "I couldn't find a reliable answer to that question in the DPS Hapur "
    "information available to me. Please check the official website "
    f"{OFFICIAL_WEBSITE} or contact the school office."
)

OUT_OF_SCOPE_ANSWER = (
    "I'm the DPS Hapur School Help Desk. I can help with school-related "
    "information such as admissions, fees, timings, transport, facilities, "
    "school rules, notices, activities and contact details. "
    "I can't provide academic tutoring or answer unrelated questions."
)

STOP_WORDS = {
    "the", "is", "a", "an", "of", "to", "in", "at", "for", "and",
    "me", "my", "i", "you", "your", "please", "can", "could",
    "tell", "what", "where", "when", "how", "does", "do", "are",
    "there", "about", "give", "show", "find", "get", "know",
    "school", "dps", "hapur", "please"
}

SCHOOL_TERMS = {
    "school", "dps", "hapur", "admission", "admissions", "fee", "fees",
    "timing", "timings", "transport", "bus", "principal", "teacher",
    "office", "notice", "notices", "facility", "facilities", "library",
    "uniform", "calendar", "holiday", "holidays", "contact", "address",
    "class", "classes", "cbse", "affiliation", "activity", "activities",
    "rule", "rules", "certificate", "result", "results", "club", "clubs",
    "meeting", "appointment", "campus", "laboratory", "lab", "sports",
    "canteen", "assembly", "exam", "examination", "event", "annual",
    "vacation", "diary", "almanac", "student", "students", "wing",
    "balvatika", "transportation", "books", "syllabus", "reception",
    "accounts", "principal", "timing", "uniform"
}

UNVERIFIED_MARKERS = (
    "[verify", "[sample", "sample ", "typically", "generally",
    "usually", "normally", "commonly", "often", "around ",
    "e.g.", "for example", "please confirm", "please verify",
    "subject to", "if active", "may be", "can vary", "varies by"
)

_gemini_client = None


# -------------------------------
# LOAD THE SCHOOL KNOWLEDGE BASE
# -------------------------------

def load_knowledge():
    try:
        with open(KNOWLEDGE_FILE, "r", encoding="utf-8") as file:
            data = json.load(file)

        if not isinstance(data, dict):
            raise ValueError("Knowledge base must be a JSON object.")

        if not isinstance(data.get("faqs"), list):
            raise ValueError("Knowledge base must contain a FAQs list.")

        return data

    except (OSError, json.JSONDecodeError, ValueError) as error:
        app.logger.error("Knowledge database error: %s", error)
        return {
            "school": "Delhi Public School, Hapur",
            "faqs": []
        }


# -------------------------------
# TEXT PROCESSING
# -------------------------------

def clean_text(text):
    text = str(text).lower()
    text = re.sub(r"[^a-z0-9\s]", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def get_words(text):
    return {
        word for word in clean_text(text).split()
        if word not in STOP_WORDS and len(word) > 1
    }


def is_reliable_faq(faq):
    answer = str(faq.get("answer", "")).strip().lower()

    if not answer:
        return False

    return not any(
        marker in answer
        for marker in UNVERIFIED_MARKERS
    )


# -------------------------------
# FAQ MATCHING
# -------------------------------

def similarity(question, faq):
    question_clean = clean_text(question)
    question_words = get_words(question)

    candidates = [faq.get("question", "")]
    candidates.extend(faq.get("variations", []))
    candidates.extend(faq.get("keywords", []))

    best_score = 0.0

    for candidate in candidates:
        candidate_clean = clean_text(candidate)

        if not candidate_clean:
            continue

        # Exact phrase match.
        if candidate_clean == question_clean:
            return 1.0

        if candidate_clean in question_clean:
            best_score = max(best_score, 0.95)

        candidate_words = get_words(candidate)

        if question_words and candidate_words:
            overlap = (
                len(question_words & candidate_words)
                / max(len(question_words), len(candidate_words))
            )
        else:
            overlap = 0.0

        fuzzy = SequenceMatcher(
            None, question_clean, candidate_clean
        ).ratio()

        best_score = max(best_score, overlap, fuzzy)

    return best_score


def find_relevant_faqs(question, faqs, limit=6):
    ranked = []

    for faq in faqs:
        if not isinstance(faq, dict):
            continue

        if not is_reliable_faq(faq):
            continue

        ranked.append((similarity(question, faq), faq))

    ranked.sort(key=lambda item: item[0], reverse=True)

    return [
        faq for score, faq in ranked[:limit]
        if score >= 0.10
    ]


# -------------------------------
# FAST ANSWER WITHOUT GEMINI
# -------------------------------

def find_confident_faq_answer(question, faqs):
    question_words = get_words(question)

    # Avoid guessing from very short questions.
    if len(question_words) < 2:
        return None

    ranked = []

    for faq in faqs:
        if not isinstance(faq, dict):
            continue

        if not is_reliable_faq(faq):
            continue

        score = similarity(question, faq)
        ranked.append((score, faq))

    ranked.sort(key=lambda item: item[0], reverse=True)

    if not ranked:
        return None

    best_score, best_faq = ranked[0]

    # Only accept a strong match.
    if best_score < 0.78:
        return None

    # Avoid answering when two FAQs are almost equally relevant.
    if len(ranked) > 1:
        second_score = ranked[1][0]

        if second_score >= 0.68:
            if best_score - second_score < 0.12:
                return None

    return best_faq.get("answer")


# -------------------------------
# GEMINI CONNECTION
# -------------------------------

def get_gemini_client():
    global _gemini_client

    if not GEMINI_API_KEY:
        return None

    if _gemini_client is None:
        _gemini_client = genai.Client(
            api_key=GEMINI_API_KEY
        )

    return _gemini_client


# -------------------------------
# SCHOOL INFORMATION CONTEXT
# -------------------------------

def build_school_context(data, relevant_faqs):
    metadata = data.get("metadata", {})

    context = {
        "school": data.get(
            "school",
            metadata.get(
                "school_name",
                "Delhi Public School, Hapur"
            )
        ),
        "tagline": metadata.get("tagline"),
        "official_website": OFFICIAL_WEBSITE,
        "verified_faq_information": [
            {
                "category": faq.get("category", ""),
                "question": faq.get("question", ""),
                "answer": faq.get("answer", "")
            }
            for faq in relevant_faqs
        ]
    }

    return json.dumps(context, ensure_ascii=False)


# -------------------------------
# CHECK UNRELATED QUESTIONS
# -------------------------------

def is_obviously_out_of_scope(question):
    words = set(clean_text(question).split())

    if words & SCHOOL_TERMS:
        return False

    follow_up_starts = (
        "and ", "also ", "what about ", "how about ",
        "then ", "is it ", "does it ", "can i ",
        "what if ", "when will "
    )

    lowered = question.strip().lower()

    if lowered.startswith(follow_up_starts):
        return False

    return True


# -------------------------------
# RULE-BASED FALLBACK
# -------------------------------

def get_rule_based_answer(question, faqs):
    ranked = []

    for faq in faqs:
        if not isinstance(faq, dict):
            continue

        if not is_reliable_faq(faq):
            continue

        ranked.append((similarity(question, faq), faq))

    ranked.sort(key=lambda item: item[0], reverse=True)

    # Use a conservative fallback match.
    if ranked and ranked[0][0] >= 0.65:
        if len(ranked) == 1 or (
            ranked[0][0] - ranked[1][0] >= 0.12
        ):
            return ranked[0][1].get(
                "answer",
                FALLBACK_ANSWER
            )

    return FALLBACK_ANSWER


# -------------------------------
# ASK GEMINI
# -------------------------------

def ask_gemini(question, school_context, history=None):
    client = get_gemini_client()

    if client is None:
        return None

    system_instruction = """
You are the DPS Hapur School Help Desk chatbot.

YOUR ONLY PURPOSE:
Answer questions about Delhi Public School, Hapur.

You can help with:
- Admissions
- Fees
- School timings
- Transport
- Facilities
- Staff and administration
- School rules
- Notices and events
- Clubs and activities
- Contact information
- Campus information

STRICT ACCURACY RULES:

1. Use the supplied SCHOOL CONTEXT for school-specific facts.

2. Never invent or guess fees, dates, bus routes, timings,
staff names, admission availability, policies, phone numbers,
email addresses or school notices.

3. If the supplied context does not contain enough information,
say that you cannot confirm the detail. Direct the user to
https://dpshapur.edu.in/ or the school office.

4. Explain verified information clearly without changing
its meaning or adding unsupported details.

5. Do not answer academic homework, general knowledge,
entertainment, coding or unrelated questions.

6. Never claim to be an official school employee or an
officially approved DPS Hapur service.

7. Keep answers concise, friendly and easy to understand.

8. Never ask users for passwords, OTPs, payment details,
or private student records.
"""

    prompt = (
        "SCHOOL CONTEXT:\n"
        f"{school_context}\n\n"
        "RECENT CONVERSATION:\n"
        f"{json.dumps(history or [], ensure_ascii=False)}\n\n"
        "STUDENT'S QUESTION:\n"
        f"{question}\n\n"
        "Answer using only the supplied school information "
        "and follow all accuracy rules."
    )

    response = client.models.generate_content(
        model=GEMINI_MODEL,
        contents=prompt,
        config=types.GenerateContentConfig(
            system_instruction=system_instruction,
            temperature=0.2,
            max_output_tokens=250
        )
    )

    answer = (response.text or "").strip()

    return answer if answer else None


# -------------------------------
# MAIN ANSWER FUNCTION
# -------------------------------

def find_answer(question, history=None):
    data = load_knowledge()
    faqs = data.get("faqs", [])

    question_clean = clean_text(question)

    if not question_clean:
        return "Please enter a question."

    # Greetings.
    greetings = {
        "hi", "hello", "hey", "good morning",
        "good afternoon", "good evening"
    }

    if question_clean in greetings:
        return (
            "Hello! Welcome to the DPS Hapur School Help Desk. "
            "How can I help you with school information today?"
        )

    # Thanks.
    if question_clean in {
        "thanks", "thank you", "thankyou",
        "thanks a lot"
    }:
        return (
            "You're welcome! I'm here to help with "
            "DPS Hapur school information."
        )

    # Block unrelated questions.
    if is_obviously_out_of_scope(question):
        return OUT_OF_SCOPE_ANSWER

    # STEP 1: Try a fast FAQ answer first.
    # This avoids a Gemini API call for clear questions.
    fast_answer = find_confident_faq_answer(
        question,
        faqs
    )

    if fast_answer:
        return fast_answer

    # STEP 2: Prepare relevant information for Gemini.
    relevant_faqs = find_relevant_faqs(
        question,
        faqs
    )

    school_context = build_school_context(
        data,
        relevant_faqs
    )

    # STEP 3: Use Gemini if the fast FAQ match was not confident.
    try:
        answer = ask_gemini(
            question,
            school_context,
            history=history
        )

        if answer:
            return answer

    except Exception as error:
        app.logger.exception(
            "Gemini request failed: %s",
            error
        )

    # STEP 4: Use a reliable FAQ fallback.
    return get_rule_based_answer(
        question,
        faqs
    )


# -------------------------------
# WEBSITE HOME PAGE
# -------------------------------

@app.route("/")
def home():
    return render_template("index.html")


# -------------------------------
# CHAT API
# -------------------------------

@app.route("/api/chat", methods=["POST"])
def chat():
    data = request.get_json(silent=True) or {}

    question = str(
        data.get("message", "")
    ).strip()

    if not question:
        return jsonify({
            "answer": "Please enter a question."
        }), 400

    if len(question) > 500:
        return jsonify({
            "answer": "Please keep your question under 500 characters."
        }), 400

    history = data.get("history", [])

    if not isinstance(history, list):
        history = []

    history = [
        item for item in history[-6:]
        if isinstance(item, dict)
        and item.get("role") in ("user", "assistant")
        and isinstance(item.get("text"), str)
    ]

    answer = find_answer(
        question,
        history=history
    )

    return jsonify({
        "answer": answer
    })


# -------------------------------
# SURPRISE QUESTION API
# -------------------------------

@app.route("/api/surprise", methods=["GET"])
def surprise():
    data = load_knowledge()
    faqs = data.get("faqs", [])

    if not faqs:
        return jsonify({
            "question": "Tell me about DPS Hapur"
        })

    selected = random.choice(faqs)

    return jsonify({
        "question": selected.get(
            "question",
            "Tell me about DPS Hapur"
        )
    })


# -------------------------------
# HEALTH CHECK API
# -------------------------------

@app.route("/api/health", methods=["GET"])
def health():
    data = load_knowledge()

    return jsonify({
        "status": "running",
        "school": data.get(
            "school",
            data.get("metadata", {}).get(
                "school_name",
                "DPS Hapur"
            )
        ),
        "faq_count": len(data.get("faqs", [])),
        "gemini_configured": bool(GEMINI_API_KEY),
        "ai_mode": (
            "hybrid-gemini"
            if GEMINI_API_KEY
            else "rule-based-fallback"
        )
    })


# -------------------------------
# RUN LOCAL SERVER
# -------------------------------

if __name__ == "__main__":
    app.run(
        host="127.0.0.1",
        port=5000,
        debug=False
    )
