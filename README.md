# 🎓 AI School Helpdesk Chatbot

A complete, beginner-to-intermediate Python + Streamlit web application that answers common school-related questions using Natural Language Processing (NLP), TF-IDF similarity, fuzzy typo correction, and an easily editable JSON knowledge base.

> **Important Note on Sample Data:** All school names, timings, fees, dates, policies, and contact details in `knowledge_base.json` are **sample data** created for school project purposes. You can customize them anytime by editing `knowledge_base.json`.

---

## ✨ Key Features

- **100% Offline NLP Engine (No Paid API Required):** Uses TF-IDF (word + character n-grams), cosine similarity, and fuzzy matching (`difflib`) to understand questions without requiring internet access or API fees.
- **50 Sample FAQs across 10 Categories:**
  1. School timings
  2. Admission procedures
  3. Subjects and curriculum
  4. School facilities
  5. Examination information
  6. Holidays and vacations
  7. School events
  8. Fees and payment information
  9. Contact information
  10. General school information
- **Handles Real-World Queries:**
  - Simple greetings (`Hi`, `Hello`, `Good morning`, `Namaste`)
  - Spelling mistakes (e.g., `"schol timmings"`, `"admisson documnts"`, `"libary facilties"`)
  - Common Hindi & Hinglish questions (e.g., `"School timing kya hai?"`, `"Garmi ki chhutti kab hoti hai?"`)
  - Helpful fallback response when an answer is not in the knowledge base (never makes up fake dates, fees, or policies).
- **Clean School-Themed UI (Navy Blue, White & Light Blue):**
  - School header with logo placeholder, welcome message, chat bubbles, **Send** & **Clear Chat** buttons, suggested question buttons, loading spinner, category filter, and a dedicated **Browse FAQ Categories** tab.
- **Privacy & Safety Guardrails:**
  - Refuses and never stores passwords, OTPs, ID numbers, bank details, or private student records.
  - Chat history lives only in the current browser session.
- **Optional OpenAI Integration:**
  - Off by default. If you paste an OpenAI API key in the sidebar, the bot strictly rephrases the matched FAQ answer without inventing new facts.

---

## 📁 Project Structure

```text
school_helpdesk/
├── .streamlit/
│   └── config.toml         # School-themed Navy/Light Blue Streamlit palette
├── app.py                  # Streamlit web frontend (UI, chat history, FAQ browser)
├── chatbot.py              # NLP matching engine (TF-IDF, fuzzy matching, Hinglish, safety)
├── knowledge_base.json     # Editable JSON file with 50 sample FAQs across 10 categories
├── requirements.txt        # Python libraries required
├── test_chatbot.py         # Automated test script for all query types
└── README.md               # Beginner-friendly guide & viva explanation
```

*(Note: Any earlier files in the parent folder such as `app.py`, `app_modern.py`, and `web_app.py` remain untouched.)*

---

## 🚀 How to Run the Project (Terminal Guide)

### Step 1: Open the Terminal in the project folder
Navigate into the `school_helpdesk` folder:

```bash
cd school_helpdesk
```

### Step 2: Install Dependencies (if not already installed)
```bash
python -m pip install -r requirements.txt
```

### Step 3: Start the Streamlit Application
```bash
python -m streamlit run app.py
```

### Step 4: Open in Your Browser
Streamlit will print a local web address in the terminal, usually:
- **Local URL:** `http://localhost:8501`

Open that link in Chrome, Edge, or any browser to use the chatbot!

---

## 🧠 How the Chatbot Works (Simple Viva Explanation)

If you are presenting this project at a school exhibition or viva, you can explain it in 5 simple steps:

1. **Knowledge Base (`knowledge_base.json`):** Stores 50 verified sample school Q&As organized into 10 categories. Each FAQ includes the main question, alternative phrasings (`variations`), and `keywords`.
2. **Text Cleaning & Hinglish Support:** When a student types a question, `chatbot.py` converts it to lowercase, removes extra punctuation, and translates common Hindi/Hinglish words (like `chhutti` → `holiday`, `pariksha` → `exam`, `samay` → `timing`).
3. **Spell-Check Correction:** Using Python's `difflib.get_close_matches`, minor typos like `"timmings"` or `"admisson"` are matched to the closest known words in our school vocabulary.
4. **TF-IDF + Cosine Similarity (Pure Python NLP):**
   - **TF-IDF** turns sentences into numbers by giving higher importance to meaningful words (like `library`, `fees`, `uniform`) and lower importance to common words (like `is`, `the`, `what`).
   - We compute both **word-level** and **character n-gram** TF-IDF vectors directly in Python (`TfidfIndex` in `chatbot.py`) so even partial words or typos still match well, with zero external C-extension issues.
   - **Cosine Similarity** measures how close the user's question vector is to each FAQ in our database.
5. **Safety & Fallback Rule:**
   - If the question mentions passwords, OTPs, or private records, the bot blocks it politely for privacy.
   - If the best similarity score is below a safe threshold (`0.21`), the bot **does not guess**—instead, it says the info is unavailable and advises contacting the school office.

---

## ✏️ How to Edit or Add New FAQs

1. Open `knowledge_base.json` in any text editor (VS Code, Notepad, etc.).
2. Find the `"faqs"` list and copy an existing entry, for example:
   ```json
   {
     "id": "GEN-06",
     "category": "General school information",
     "question": "Does the school have a canteen?",
     "variations": [
       "Is food available in school?",
       "School canteen facility"
     ],
     "keywords": ["canteen", "food", "snacks", "lunch"],
     "answer": "[Sample Info] Yes, the school has a hygienic canteen serving healthy snacks during lunch break."
   }
   ```
3. Save `knowledge_base.json`.
4. Click **"🔄 Reload Knowledge Base"** in the Streamlit sidebar (no restart needed!).

---

## 🧪 Running the Automated Tests

To verify all chatbot features from the terminal:

```bash
python test_chatbot.py
```

This tests greetings, timings, admissions, subjects, holidays, facilities, out-of-scope fallbacks, spelling mistakes, Hindi/Hinglish queries, and privacy guardrails.
