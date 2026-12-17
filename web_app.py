
import json
import re
from pathlib import Path
from difflib import SequenceMatcher

import customtkinter as ctk


# ==========================================
# DPS HAPUR AI ASSISTANT - MODERN EDITION
# ==========================================

BASE_DIR = Path(__file__).resolve().parent
KNOWLEDGE_FILE = BASE_DIR / "knowledge.json"

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

BG = "#0B1220"
SIDEBAR = "#111C30"
PANEL = "#17263D"
CARD = "#1E304B"
BLUE = "#3289E8"
LIGHT_BLUE = "#80BFFF"
WHITE = "#F1F5F9"
MUTED = "#94A3B8"


# ==========================================
# AI KNOWLEDGE ENGINE
# ==========================================

class SchoolAIEngine:

    def __init__(self):
        self.knowledge = []
        self.load_knowledge()

    def load_knowledge(self):
        try:
            with open(KNOWLEDGE_FILE, "r", encoding="utf-8") as f:
                self.knowledge = json.load(f)

        except (FileNotFoundError, json.JSONDecodeError):
            self.knowledge = []

    def similarity(self, a, b):

        a_words = set(re.findall(r"\w+", a.lower()))
        b_words = set(re.findall(r"\w+", b.lower()))

        if not a_words or not b_words:
            return 0

        overlap = len(a_words & b_words) / len(a_words | b_words)

        sequence = SequenceMatcher(
            None, a.lower(), b.lower()
        ).ratio()

        return 0.7 * overlap + 0.3 * sequence

    def get_answer(self, question, subject):

        records = [
            item for item in self.knowledge
            if subject == "All Subjects"
            or item.get("category") == subject
        ]

        best_record = None
        best_score = 0

        for item in records:

            candidates = (
                [item.get("question", "")]
                + item.get("examples", [])
            )

            for candidate in candidates:

                score = self.similarity(question, candidate)

                if score > best_score:
                    best_score = score
                    best_record = item

        if best_record is None or best_score < 0.15:
            return (
                "I couldn't find a matching answer in my database. "
                "Try another question or ask an administrator "
                "to add this information."
            )

        return best_record.get(
            "answer",
            "Sorry, an answer is not available."
        )


# ==========================================
# MAIN APPLICATION
# ==========================================

class DPSAssistant(ctk.CTk):

    def __init__(self):

        super().__init__()

        self.title("DPS Hapur | AI School Assistant")
        self.geometry("1250x800")
        self.minsize(950, 650)

        self.configure(fg_color=BG)

        self.ai = SchoolAIEngine()
        self.subject = "All Subjects"

        self.create_layout()

        self.show_welcome()

    # ======================================
    # MAIN LAYOUT
    # ======================================

    def create_layout(self):

        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self.create_sidebar()
        self.create_main_area()

    # ======================================
    # SIDEBAR
    # ======================================

    def create_sidebar(self):

        self.sidebar = ctk.CTkFrame(
            self,
            width=255,
            corner_radius=0,
            fg_color=SIDEBAR
        )

        self.sidebar.grid(
            row=0, column=0, sticky="nsew"
        )

        self.sidebar.grid_propagate(False)

        # BRAND

        ctk.CTkLabel(
            self.sidebar,
            text="✦ DPS HAPUR",
            font=("Arial", 25, "bold"),
            text_color=LIGHT_BLUE
        ).pack(pady=(35, 4))

        ctk.CTkLabel(
            self.sidebar,
            text="AI SCHOOL ASSISTANT",
            font=("Arial", 11, "bold"),
            text_color=MUTED
        ).pack(pady=(0, 35))

        self.sidebar_button(
            "＋   New Conversation",
            self.new_chat
        )

        ctk.CTkLabel(
            self.sidebar,
            text="LEARNING CATEGORIES",
            font=("Arial", 11, "bold"),
            text_color=MUTED
        ).pack(
            anchor="w",
            padx=20,
            pady=(35, 12)
        )

        subjects = [
            ("◈", "All Subjects"),
            ("▣", "School Information"),
            ("✧", "Science"),
            ("∑", "Mathematics"),
            ("▤", "English"),
            ("◎", "Social Science"),
            ("◇", "Artificial Intelligence")
        ]

        for icon, name in subjects:

            self.sidebar_button(
                f"{icon}   {name}",
                lambda s=name: self.select_subject(s)
            )

        # BOTTOM SECTION

        bottom = ctk.CTkFrame(
            self.sidebar,
            fg_color="transparent"
        )

        bottom.pack(
            side="bottom",
            fill="x",
            padx=18,
            pady=25
        )

        ctk.CTkFrame(
            bottom,
            height=1,
            fg_color="#30415B"
        ).pack(fill="x", pady=(0, 20))

        ctk.CTkLabel(
            bottom,
            text="SERVICE BEFORE SELF",
            font=("Arial", 12, "bold"),
            text_color=LIGHT_BLUE
        ).pack(pady=5)

        ctk.CTkLabel(
            bottom,
            text="DPS Hapur",
            font=("Arial", 11),
            text_color=MUTED
        ).pack()

    def sidebar_button(self, text, command):

        button = ctk.CTkButton(
            self.sidebar,
            text=text,
            height=43,
            corner_radius=9,
            anchor="w",
            fg_color="transparent",
            hover_color="#263B59",
            text_color=WHITE,
            font=("Arial", 13),
            command=command
        )

        button.pack(
            fill="x",
            padx=12,
            pady=3
        )

    # ======================================
    # MAIN AREA
    # ======================================

    def create_main_area(self):

        self.main = ctk.CTkFrame(
            self,
            fg_color=BG,
            corner_radius=0
        )

        self.main.grid(
            row=0, column=1,
            sticky="nsew",
            padx=25,
            pady=22
        )

        self.main.grid_columnconfigure(0, weight=1)
        self.main.grid_rowconfigure(1, weight=1)

        self.create_header()
        self.create_chat_area()
        self.create_input_area()

    # ======================================
    # HEADER
    # ======================================

    def create_header(self):

        header = ctk.CTkFrame(
            self.main,
            fg_color="transparent"
        )

        header.grid(
            row=0, column=0,
            sticky="ew",
            pady=(0, 18)
        )

        header.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            header,
            text="DPS Hapur AI Assistant",
            font=("Arial", 27, "bold"),
            text_color=WHITE
        ).grid(row=0, column=0, sticky="w")

        ctk.CTkLabel(
            header,
            text="Your intelligent digital learning companion",
            font=("Arial", 13),
            text_color=MUTED
        ).grid(row=1, column=0, sticky="w", pady=5)

        self.status = ctk.CTkLabel(
            header,
            text="●  DATABASE READY",
            text_color="#4ADE80",
            font=("Arial", 11, "bold")
        )

        self.status.grid(
            row=0, column=1,
            rowspan=2,
            padx=10
        )

    # ======================================
    # CHAT AREA
    # ======================================

    def create_chat_area(self):

        self.chat_frame = ctk.CTkScrollableFrame(
            self.main,
            fg_color=PANEL,
            corner_radius=17
        )

        self.chat_frame.grid(
            row=1, column=0,
            sticky="nsew",
            pady=(0, 15)
        )

        self.chat_frame.grid_columnconfigure(0, weight=1)

    # ======================================
    # INPUT AREA
    # ======================================

    def create_input_area(self):

        container = ctk.CTkFrame(
            self.main,
            fg_color=PANEL,
            corner_radius=15
        )

        container.grid(
            row=2, column=0,
            sticky="ew"
        )

        container.grid_columnconfigure(0, weight=1)

        self.entry = ctk.CTkEntry(
            container,
            height=52,
            placeholder_text="Ask DPS AI anything...",
            fg_color=CARD,
            border_width=0,
            corner_radius=10,
            font=("Arial", 14)
        )

        self.entry.grid(
            row=0, column=0,
            sticky="ew",
            padx=(12, 8),
            pady=12
        )

        self.entry.bind(
            "<Return>",
            self.send_message
        )

        ctk.CTkButton(
            container,
            text="Send  ➤",
            width=115,
            height=46,
            corner_radius=10,
            fg_color=BLUE,
            hover_color="#2473C7",
            font=("Arial", 13, "bold"),
            command=self.send_message
        ).grid(
            row=0, column=1,
            padx=(5, 12)
        )

        ctk.CTkLabel(
            self.main,
            text="DPS Hapur AI Assistant  •  Educational Support",
            font=("Arial", 10),
            text_color="#718096"
        ).grid(
            row=3, column=0,
            pady=(9, 0)
        )

    # ======================================
    # WELCOME DASHBOARD
    # ======================================

    def show_welcome(self):

        self.add_message(
            "DPS AI",
            "Welcome to DPS Hapur AI Assistant!\n\n"
            "I am here to help students with their learning. "
            "Select a subject or ask me a question to get started."
        )

        ctk.CTkLabel(
            self.chat_frame,
            text="QUICK QUESTIONS",
            font=("Arial", 12, "bold"),
            text_color=LIGHT_BLUE
        ).pack(
            anchor="w",
            padx=18,
            pady=(25, 10)
        )

        questions = [
            "What is artificial intelligence?",
            "Explain photosynthesis.",
            "What is democracy?",
            "What is the motto of DPS Hapur?"
        ]

        for question in questions:

            ctk.CTkButton(
                self.chat_frame,
                text="↗   " + question,
                height=42,
                corner_radius=9,
                anchor="w",
                fg_color=CARD,
                hover_color="#304969",
                text_color=WHITE,
                font=("Arial", 12),
                command=lambda q=question: self.ask_question(q)
            ).pack(
                fill="x",
                padx=18,
                pady=5
            )

    # ======================================
    # CHAT MESSAGE DISPLAY
    # ======================================

    def add_message(self, sender, message):

        is_user = sender == "You"

        bubble = ctk.CTkFrame(
            self.chat_frame,
            fg_color="#205B91" if is_user else CARD,
            corner_radius=13
        )

        bubble.pack(
            anchor="e" if is_user else "w",
            padx=18,
            pady=9
        )

        ctk.CTkLabel(
            bubble,
            text=sender,
            font=("Arial", 11, "bold"),
            text_color=LIGHT_BLUE
        ).pack(
            anchor="w",
            padx=14,
            pady=(10, 3)
        )

        ctk.CTkLabel(
            bubble,
            text=message,
            font=("Arial", 13),
            text_color=WHITE,
            justify="left",
            wraplength=650
        ).pack(
            anchor="w",
            padx=14,
            pady=(3, 12)
        )

        self.after(100, self.scroll_bottom)

    def scroll_bottom(self):

        self.chat_frame._parent_canvas.yview_moveto(1.0)

    # ======================================
    # SEND MESSAGE
    # ======================================

    def send_message(self, event=None):

        question = self.entry.get().strip()

        if question:
            self.ask_question(question)

    def ask_question(self, question):

        self.entry.delete(0, "end")

        self.add_message("You", question)

        answer = self.ai.get_answer(
            question,
            self.subject
        )

        self.add_message("DPS AI", answer)

    # ======================================
    # SUBJECT SELECTION
    # ======================================

    def select_subject(self, subject):

        self.subject = subject

        self.add_message(
            "DPS AI",
            f"Subject changed to {subject}. "
            "You can now ask your questions."
        )

    # ======================================
    # NEW CHAT
    # ======================================

    def new_chat(self):

        for widget in self.chat_frame.winfo_children():
            widget.destroy()

        self.show_welcome()

    # ======================================


if __name__ == "__main__":

    app = DPSAssistant()
    app.mainloop()
