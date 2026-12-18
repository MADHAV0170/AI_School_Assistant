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

# Configure these in Render -> Environment.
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
    "school rules, notices, activities and contact details. I can't provide "
    "academic tutoring or answer unrelated questions."
)

STOP_WORDS = {
    "the", "is", "a", "an", "of", "to", "in", "at", "for", "and",
    "me", "my", "i", "you", "your", "please", "can", "could",
    "tell", "what", "where", "when", "how", "does", "do", "are",
    "there", "about", "give", "show", "find", "get", "know",
    "school", "dps", "hapur"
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
    "vacation", "diary", "almanac", "teacher", "student", "students",
    "wing", "balvatika", "transportation", "uniform", "books", "syllabus"
}

# These words indicate that a JSON answer is a placeholder, estimate, or
# needs confirmation. Such answers are NOT sent to Gemini as verified facts.
UNVERIFIED_MARKERS = (
    "[verify", "[sample", "sample ", "typically", "generally", "usually",
    "normally", "commonly", "often", "around ", "e.g.", "for example",
    "please confirm", "please verify", "subject to", "if active",
    "may be", "can vary", "varies by"
)

_gemini_client = None


def load_knowledge():
    try:
        with open(KNOWLEDGE_FILE, "r", encoding="utf-8") as file:
            data = json.load(file)

        if not isinstance(data, dict) or not isinstance(data.get("faqs"), list):
            raise ValueError("knowledge_base.json must contain a 'faqs' list.")

        return data

    except (OSError, json.JSONDecodeError, ValueError) as error:
        app.logger.error("Knowledge database error: %s", error)
        return {"school": "Delhi Public School, Hapur", "faqs": []}


def clean_text(text):
    return re.sub(r"[^a-z0-9\s]", " ", str(text).lower()).strip()


def get_words(text):
    return {
        word for word in clean_text(text).split()
        if word not in STOP_WORDS and len(word) > 1
    }


def is_reliable_faq(faq):
    answer = str(faq.get("answer", "")).strip().lower()
    if not answer:
        return False
    return not any(marker in answer for marker in UNVERIFIED_MARKERS)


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

        if candidate_clean and candidate_clean in question_clean:
            best_score = max(best_score, 1.0)

        candidate_words = get_words(candidate)
        if question_words and candidate_words:
            overlap = len(question_words & candidate_words) / min(
                len(question_words), len(candidate_words)
            )
        else:
            overlap = 0.0

        fuzzy = SequenceMatcher(
            None, question_clean, candidate_clean
        ).ratio()

        best_score = max(best_score, overlap, fuzzy)

    return best_score


def get_gemini_client():
    global _gemini_client
    if not GEMINI_API_KEY:
        return None
    if _gemini_client is None:
        _gemini_client = genai.Client(api_key=GEMINI_API_KEY)
    return _gemini_client


def find_relevant_faqs(question, faqs, limit=8):
    ranked = []
    for faq in faqs:
        if not is_reliable_faq(faq):
            continue
        ranked.append((similarity(question, faq), faq))

    ranked.sort(key=lambda item: item[0], reverse=True)
    return [faq for score, faq in ranked[:limit] if score >= 0.08]


def build_school_context(data, relevant_faqs):
    metadata = data.get("metadata", {})
    context = {
        "school": data.get("school", metadata.get("school_name", "Delhi Public School, Hapur")),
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


def is_obviously_out_of_scope(question):
    words = set(clean_text(question).split())
    if words & SCHOOL_TERMS:
        return False

    # Follow-up phrases can refer to the school from the prior chat.
    follow_up_starts = (
        "and ", "also ", "what about ", "how about ", "then ",
        "is it ", "does it ", "can i ", "what if ", "when will "
    )
    lowered = question.strip().lower()
    if lowered.startswith(follow_up_starts):
        return False

    return True


def get_rule_based_answer(question, faqs):
    ranked = sorted(
        ((similarity(question, faq), faq) for faq in faqs if is_reliable_faq(faq)),
        key=lambda item: item[0],
        reverse=True
    )
    if ranked and ranked[0][0] >= 0.42:
        return ranked[0][1].get("answer", FALLBACK_ANSWER)
    return FALLBACK_ANSWER


def ask_gemini(question, school_context, history=None):
    client = get_gemini_client()
    if client is None:
        return None

    system_instruction = """
You are the DPS Hapur School Help Desk chatbot.

YOUR ONLY PURPOSE:
Answer questions about Delhi Public School, Hapur. Examples include admissions,
school timings, fees, transport, facilities, staff/administration, school rules,
school events, notices, clubs, contact information and campus information.

STRICT ACCURACY RULES:
1. Use the supplied SCHOOL CONTEXT as the source of school-specific facts.
2. Do not invent or guess fees, dates, bus routes, timings, staff names,
   admission availability, policies, phone numbers, email addresses or notices.
3. The context contains only relevant FAQ entries whose answers do not appear
   to be sample estimates or marked for verification. If it does not contain
   enough information, say that you cannot confirm the detail and direct the
   user to the official website https://dpshapur.edu.in/ or the school office.
4. You may explain verified information in clearer, natural language. Do not
   change its meaning or add unsupported details.
5. If the question is about a different school, an academic lesson/homework,
   general knowledge, entertainment, coding, or anything unrelated to DPS
   Hapur school administration, politely give the school-helpdesk scope message.
6. Never claim that you are an official school employee or an officially
   approved DPS Hapur service. You are a school-helpdesk project chatbot.
7. Keep answers clear, friendly and reasonably concise.
8. Do not ask users to share passwords, OTPs, payment details, private student
   records, or other sensitive personal information.
"""

    prompt = (
        "SCHOOL CONTEXT (JSON):\n"
        f"{school_context}\n\n"
        "RECENT CONVERSATION (may be empty):\n"
        f"{json.dumps(history or [], ensure_ascii=False)}\n\n"
        "STUDENT'S QUESTION:\n"
        f"{question}\n\n"
        "Answer according to the rules. If the question is not about DPS Hapur "
        "school information, use the school-helpdesk scope response."
    )

    response = client.models.generate_content(
        model=GEMINI_MODEL,
        contents=prompt,
        config=types.GenerateContentConfig(
            system_instruction=system_instruction,
            temperature=0.2,
            max_output_tokens=450
        )
    )

    answer = (response.text or "").strip()
    return answer if answer else None


def find_answer(question, history=None):
    data = load_knowledge()
    faqs = data.get("faqs", [])

    question_clean = clean_text(question)

    if question_clean in {
        "hi", "hello", "hey", "good morning",
        "good afternoon", "good evening"
    }:
        return (
            "Hello! Welcome to the DPS Hapur School Help Desk. "
            "How can I help you with school information today?"
        )

    if any(word in question_clean.split() for word in ("thanks", "thank", "thankyou")):
        return "You're welcome! I'm here to help with DPS Hapur school information."

    # Block clearly unrelated queries before sending them to Gemini.
    if is_obviously_out_of_scope(question):
        return OUT_OF_SCOPE_ANSWER

    relevant_faqs = find_relevant_faqs(question, faqs)
    school_context = build_school_context(data, relevant_faqs)

    # Gemini is the primary answer generator when an API key is configured.
    try:
        answer = ask_gemini(question, school_context, history=history)
        if answer:
            return answer
    except Exception as error:
        # Keep technical details in Render logs, not in the public chat.
        app.logger.exception("Gemini request failed: %s", error)

    # If Gemini is unavailable, use a reliable matching FAQ if possible.
    return get_rule_based_answer(question, faqs)


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/api/chat", methods=["POST"])
def chat():
    data = request.get_json(silent=True) or {}
    question = str(data.get("message", "")).strip()

    if not question:
        return jsonify({"answer": "Please enter a question."}), 400

    if len(question) > 500:
        return jsonify({
            "answer": "Please keep your question under 500 characters."
        }), 400

    # Optional history support. Existing frontend requests continue to work
    # without needing any interface changes.
    history = data.get("history", [])
    if not isinstance(history, list):
        history = []
    history = [
        item for item in history[-6:]
        if isinstance(item, dict)
        and item.get("role") in ("user", "assistant")
        and isinstance(item.get("text"), str)
    ]

    answer = find_answer(question, history=history)
    return jsonify({"answer": answer})


@app.route("/api/surprise", methods=["GET"])
def surprise():
    data = load_knowledge()
    faqs = data.get("faqs", [])

    if not faqs:
        return jsonify({"question": "Tell me about DPS Hapur"})

    selected = random.choice(faqs)
    return jsonify({
        "question": selected.get("question", "Tell me about DPS Hapur")
    })


@app.route("/api/health", methods=["GET"])
def health():
    data = load_knowledge()
    return jsonify({
        "status": "running",
        "school": data.get("school", data.get("metadata", {}).get(
            "school_name", "DPS Hapur"
        )),
        "faq_count": len(data.get("faqs", [])),
        "gemini_configured": bool(GEMINI_API_KEY),
        "ai_mode": "hybrid-gemini" if GEMINI_API_KEY else "rule-based-fallback"
    })


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
