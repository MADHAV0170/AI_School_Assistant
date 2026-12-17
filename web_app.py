
from flask import Flask, render_template, request, jsonify
from pathlib import Path
import json
import random
import re
from difflib import SequenceMatcher

app = Flask(__name__)

BASE_DIR = Path(__file__).resolve().parent
KNOWLEDGE_FILE = BASE_DIR / "knowledge_base.json"

FALLBACK_ANSWER = (
    "I couldn't find a reliable answer to that question in my DPS Hapur "
    "school information database.\n\n"
    "Please check the official website: https://dpshapur.edu.in/ "
    "or contact the school reception at 9758111345 or 9758111346."
)

OUT_OF_SCOPE_ANSWER = (
    "I'm the DPS Hapur School Help Desk, so I can answer questions about "
    "the school rather than teach academic subjects or answer unrelated questions.\n\n"
    "You can ask me about admissions, fees, timings, transport, facilities, "
    "school rules, notices, activities and contact details."
)

STOP_WORDS = {
    "the", "is", "a", "an", "of", "to", "in", "at", "for", "and",
    "me", "my", "i", "you", "your", "please", "can", "could",
    "tell", "what", "where", "when", "how", "does", "do", "are",
    "there", "about", "give", "show", "find", "get", "know",
    "school", "dps", "hapur"
}


def load_knowledge():
    try:
        with open(KNOWLEDGE_FILE, "r", encoding="utf-8") as file:
            data = json.load(file)

        if not isinstance(data, dict):
            raise ValueError("knowledge.json must contain a JSON object.")

        if not isinstance(data.get("faqs"), list):
            raise ValueError("The faqs section must be a list.")

        return data

    except (OSError, json.JSONDecodeError, ValueError) as error:
        print("Knowledge database error:", error)
        return {"school": "DPS Hapur", "faqs": []}


def clean_text(text):
    return re.sub(r"[^a-z0-9\s]", " ", str(text).lower()).strip()


def get_words(text):
    return {
        word for word in clean_text(text).split()
        if word not in STOP_WORDS and len(word) > 1
    }


def similarity(question, faq):
    question_clean = clean_text(question)

    candidates = [faq.get("question", "")]
    candidates.extend(faq.get("keywords", []))

    best_score = 0

    question_words = get_words(question)

    for candidate in candidates:
        candidate_clean = clean_text(candidate)

        if not candidate_clean:
            continue

        if candidate_clean in question_clean:
            best_score = max(best_score, 1.0)

        candidate_words = get_words(candidate)

        if question_words and candidate_words:
            overlap = len(question_words & candidate_words)
            overlap_score = overlap / min(
                len(question_words), len(candidate_words)
            )
        else:
            overlap_score = 0

        fuzzy_score = SequenceMatcher(
            None, question_clean, candidate_clean
        ).ratio()

        score = max(overlap_score, fuzzy_score)
        best_score = max(best_score, score)

    return best_score


def find_answer(question):
    data = load_knowledge()
    faqs = data.get("faqs", [])

    if not faqs:
        return FALLBACK_ANSWER

    question_clean = clean_text(question)

    if question_clean in {"hi", "hello", "hey", "good morning",
                           "good afternoon", "good evening"}:
        return (
            "Hello! Welcome to the DPS Hapur School Help Desk. "
            "How can I help you with school information today?"
        )

    if any(word in question_clean.split() for word in
           ["thanks", "thank", "thankyou"]):
        return (
            "You're welcome! I'm here to help with DPS Hapur school information."
        )

    ranked = []

    for faq in faqs:
        score = similarity(question, faq)
        ranked.append((score, faq))

    ranked.sort(key=lambda item: item[0], reverse=True)

    best_score, best_faq = ranked[0]

    if best_score >= 0.30:
        return best_faq.get("answer", FALLBACK_ANSWER)

    # Clearly identify questions outside the school's help-desk purpose.
    school_terms = {
        "admission", "admissions", "fee", "fees", "timing", "timings",
        "transport", "bus", "school", "principal", "teacher", "office",
        "notice", "notices", "facility", "facilities", "library",
        "uniform", "calendar", "holiday", "holidays", "contact",
        "address", "class", "classes", "cbse", "affiliation",
        "activity", "activities", "rule", "rules", "certificate",
        "result", "results", "club", "clubs", "meeting", "appointment"
    }

    words = set(question_clean.split())

    if words & school_terms:
        return FALLBACK_ANSWER

    return OUT_OF_SCOPE_ANSWER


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

    answer = find_answer(question)

    return jsonify({"answer": answer})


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
            "question", "Tell me about DPS Hapur"
        )
    })


@app.route("/api/health", methods=["GET"])
def health():
    data = load_knowledge()

    return jsonify({
        "status": "running",
        "school": data.get("school", "DPS Hapur"),
        "faq_count": len(data.get("faqs", []))
    })


if __name__ == "__main__":
    app.run(
        host="127.0.0.1",
        port=5000,
        debug=False
    )
