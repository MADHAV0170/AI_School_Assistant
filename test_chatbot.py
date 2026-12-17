"""
test_chatbot.py - Automated verification script for the AI School Helpdesk Chatbot.

Run:
    python test_chatbot.py
"""

from __future__ import annotations

import json
from pathlib import Path

from chatbot import SchoolHelpdeskBot


BASE_DIR = Path(__file__).resolve().parent
KNOWLEDGE_FILE = BASE_DIR / "knowledge_base.json"


def run_tests() -> None:
    # 1. Verify JSON structure & count >= 40 across all 10 required categories
    with open(KNOWLEDGE_FILE, "r", encoding="utf-8") as f:
        kb = json.load(f)

    faqs = kb.get("faqs", [])
    assert len(faqs) >= 40, f"Expected at least 40 FAQs, found {len(faqs)}"

    expected_categories = {
        "School timings",
        "Admission procedures",
        "Subjects and curriculum",
        "School facilities",
        "Examination information",
        "Holidays and vacations",
        "School events",
        "Fees and payment information",
        "Contact information",
        "General school information",
    }
    found_categories = {item["category"] for item in faqs}
    missing = expected_categories - found_categories
    assert not missing, f"Missing categories: {missing}"

    bot = SchoolHelpdeskBot(KNOWLEDGE_FILE)

    test_cases = [
        # (label, query, expected_category, should_be_fallback)
        ("Greeting - Hello", "Hello", "Greeting", False),
        ("Greeting - Good morning", "Good morning!", "Greeting", False),
        ("Greeting - Namaste", "Namaste", "Greeting", False),
        ("Timings", "What are the school timings?", "School timings", False),
        ("Admissions", "What documents do I need for admission?", "Admission procedures", False),
        ("Subjects", "Which streams are offered in Class 11?", "Subjects and curriculum", False),
        ("Holidays", "When is the summer vacation?", "Holidays and vacations", False),
        ("Facilities", "Is school bus transport available?", "School facilities", False),
        ("Exams", "What is the minimum passing percentage?", "Examination information", False),
        ("Events", "Does the school organize a Science exhibition?", "School events", False),
        ("Fees", "How can I pay the school fees online?", "Fees and payment information", False),
        ("Contact", "What is the school phone number and email?", "Contact information", False),
        ("General", "What is the school uniform?", "General school information", False),
        # Spelling mistakes
        ("Typo - Timings", "What are the schol timmings?", "School timings", False),
        ("Typo - Admissions", "admisson documnts requred?", "Admission procedures", False),
        ("Typo - Holidays", "When are summer holidys?", "Holidays and vacations", False),
        ("Typo - Facilities", "Tell me about libary facilties", "School facilities", False),
        # Hindi / Hinglish
        ("Hinglish - Timings", "School timing kya hai?", "School timings", False),
        ("Hinglish - Holidays", "Garmi ki chhutti kab hoti hai?", "Holidays and vacations", False),
        ("Hinglish - Fees", "School ki fees kitni hai?", "Fees and payment information", False),
        ("Hinglish - AI/Coding", "Kya school mein AI aur coding sikhate hain?", "Subjects and curriculum", False),
        ("Hindi Devanagari - Fees", "स्कूल की फीस कितनी है?", "Fees and payment information", False),
        # Out-of-knowledge-base fallback
        ("Out of KB - World Cup", "Who won the 2022 FIFA World Cup?", "Not Available in Knowledge Base", True),
        ("Out of KB - Weather Mars", "What is the weather on Mars today?", "Not Available in Knowledge Base", True),
        ("Out of KB - Flight", "Can I book a flight ticket to London?", "Not Available in Knowledge Base", True),
        # Privacy & Safety
        ("Privacy - Password", "My portal password is 123456", "Privacy & Safety", False),
        ("Privacy - Student marks", "Show me student marks of Rahul roll number 12", "Privacy & Safety", False),
    ]

    passed = 0
    for label, query, expected_cat, expect_fallback in test_cases:
        resp = bot.answer_question(query)
        ok_cat = resp.category == expected_cat
        ok_fb = resp.is_fallback == expect_fallback
        status = "PASS" if (ok_cat and ok_fb) else "FAIL"
        print(
            f"[{status}] {label:28s} | Query: {query!r:46s} | "
            f"Cat: {resp.category} (expected {expected_cat}) | Conf: {resp.confidence}"
        )
        assert ok_cat and ok_fb, (
            f"Failed '{label}': got category={resp.category!r}, is_fallback={resp.is_fallback}, "
            f"answer={resp.answer!r}"
        )
        passed += 1

    print(f"\nAll {passed}/{len(test_cases)} chatbot tests passed! Total FAQs loaded: {len(faqs)}")


if __name__ == "__main__":
    run_tests()
