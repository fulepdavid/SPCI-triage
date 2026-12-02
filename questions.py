from datetime import datetime
import queue
import random
import time
import tkinter as tk
import logging
from PIL import Image, ImageTk
import customtkinter as ctk

from config import ANSWER_GUARD_SECONDS, SHOW_IMAGE_OVERLAY, SIMULATE_DEVICES, resource_path
from theme import COLORS, FONTS, KEY, RADIUS, SIZES
from validation import validate
from widgets import VirtualKeyboard

log = logging.getLogger("questions")

COMPACT_MAX_OPTIONS = 3
COMPACT_MAX_CHARS = 18
COMPACT_CARD_W = 400
COMPACT_CARD_H = 200

def _action_button(parent, text, command, **overrides):
    style = dict(
        height=SIZES["key_height"],
        width=260,
        corner_radius=RADIUS["key"],
        fg_color=COLORS["primary"],
        hover_color=COLORS["primary_hover"],
        text_color=COLORS["white"],
        border_width=0,
        font=FONTS["key"],
    )
    style.update(overrides)
    return ctk.CTkButton(parent, text=text, command=command, **style)


def bp_answer(r):
    """Measured values for the PDF: one row per value, always Hungarian.
    'data' keeps the raw values for the hospital integration."""
    spo2 = "Nincs adat" if r["spo2"] is None else f"{r['spo2']} %"
    spo2_pulse = "Nincs adat" if r["spo2_pulse"] is None or r["spo2"] is None else f"{r['spo2_pulse']}/perc"
    return {
        "rows": [
            ("Szisztolés vérnyomás", f"{r['nibp_sys']} mmHg"),
            ("Diasztolés vérnyomás", f"{r['nibp_dia']} mmHg"),
            ("Átlagnyomás (MAP)", f"{r['nibp_mean']} mmHg"),
            ("Pulzus (vérnyomásmérő)", f"{r['nibp_pulse']}/perc"),
            ("SpO2", spo2),
            ("Pulzus (SpO2)", spo2_pulse),
        ],
        "data": {
            "nibp_sys": r["nibp_sys"],
            "nibp_dia": r["nibp_dia"],
            "nibp_mean": r["nibp_mean"],
            "nibp_pulse": r["nibp_pulse"],
            "spo2": r["spo2"],
            "spo2_pulse": r["spo2_pulse"],
            "measured_at": r["measured_at"],
        },
    }



def _answer_hu(value):
    if isinstance(value, dict):
        return value.get("hu")
    return value


def _is_yes(value):
    text = _answer_hu(value)
    if isinstance(text, str):
        return text.strip().lower() == "igen"
    return False


def _to_float(value):
    if isinstance(value, (int, float)):
        return float(value)
    if isinstance(value, str):
        try:
            return float(value.replace(",", ".").split()[0])
        except ValueError:
            return None
    return None


def _bp_data(answers):
    for entry in answers:
        val = entry.get("answer")
        if isinstance(val, dict) and isinstance(val.get("data"), dict):
            return val["data"]
    return {}


def evaluate_triage(answers):
    """Computes the triage category (T2-T5) from recorded answers and vitals.
    Returns None for questionnaires without triage rules."""
    by_id = {entry["id"]: entry["answer"] for entry in answers if entry.get("id")}

    # --- 1. Láz ---
    if "LAZ_KIUTES" in by_id:
        if _is_yes(by_id.get("LAZ_KIUTES")) or _is_yes(by_id.get("LAZ_DAGANAT_IMMUN")):
            return "T2"

        temp = _to_float(by_id.get("LAZ_HOMERSEKLET"))
        bp = _bp_data(answers)
        sys_bp = _to_float(bp.get("nibp_sys"))
        hr = _to_float(bp.get("nibp_pulse"))
        if hr is None:
            hr = _to_float(bp.get("spo2_pulse"))

        flags = [
            None if temp is None else temp > 38.0,
            None if sys_bp is None else sys_bp < 100.0,
            None if hr is None else hr > 100.0,
        ]
        positives = sum(1 for f in flags if f is True)
        missing = sum(1 for f in flags if f is None)

        if positives >= 2:
            return "T3"
        if missing > 0:
            return "Nem meghatározható (hiányzó mérési adat)"
        if positives == 1:
            return "T4"
        return "T5"

    # --- 2. Mellkasi fájdalom ---
    if "MELLKAS_KARDIOLOGIA" in by_id:
        if _is_yes(by_id.get("MELLKAS_KARDIOLOGIA")) or _is_yes(by_id.get("MELLKAS_NYOMO")):
            return "T2"

        intensity = (_answer_hu(by_id.get("MELLKAS_EROSSEG")) or "").strip().lower()
        over_2_weeks = _is_yes(by_id.get("MELLKAS_KET_HET"))
        deep_pain = _is_yes(by_id.get("MELLKAS_MELYEN"))

        if "8" in intensity:
            if not over_2_weeks and deep_pain:
                return "T2"
            if over_2_weeks and not deep_pain:
                return "T4"
            return "T3"

        if "4 és 7" in intensity:
            if not over_2_weeks and deep_pain:
                return "T3"
            if over_2_weeks and not deep_pain:
                return "T5"
            return "T4"

        if "4 alatt" in intensity:
            if over_2_weeks and not deep_pain:
                return "T5"
            return "T4"

        return "Nem meghatározható"

    # --- 3. Orrvérzés ---
    if "ORR_VERZEKENYSEG" in by_id:
        bleeding_disorder = _is_yes(by_id.get("ORR_VERZEKENYSEG"))
        icu = _is_yes(by_id.get("ORR_INTENZIV"))
        controlled = _is_yes(by_id.get("ORR_CSILLAPITHATO"))
        currently_bleeding = _is_yes(by_id.get("ORR_JELENLEG_VERZIK"))
        first_time = _is_yes(by_id.get("ORR_ELSO_ALKALOM"))

        if bleeding_disorder and icu:
            return "T2"
        if not controlled:
            return "T2"
        if bleeding_disorder:
            return "T3"
        if currently_bleeding:
            return "T3"
        if first_time:
            return "T4"
        return "T5"

    return None


class QuestionMixin:
    """Renders one question at a time and stores the answers."""

 
    def _is_compact(self, q):
        options = q["options"]
        if not 2 <= len(options) <= COMPACT_MAX_OPTIONS:
            return False
        return all(len(self.tr(opt)) <= COMPACT_MAX_CHARS for opt in options)

    def _show_compact_choice(self, q):
        self.choice_var = tk.StringVar(value="")
        self.choice_widgets = []

        # One row, centred both ways in the question area. Nothing stretches.
        row = ctk.CTkFrame(self.btn_frame, fg_color="transparent")
        row.pack(expand=True)

        for i, opt in enumerate(q["options"]):
            card = ctk.CTkFrame(row, fg_color=COLORS["white"], border_width=1.5,
                                border_color=COLORS["border"], corner_radius=14,
                                width=COMPACT_CARD_W, height=COMPACT_CARD_H)
            card.grid(row=0, column=i, padx=14, pady=10)
            card.grid_propagate(False)

            radio = ctk.CTkRadioButton(
                card,
                text=self.tr(opt),
                variable=self.choice_var,
                value=str(i),
                font=FONTS["body"],
                text_color=COLORS["text"],
                fg_color=COLORS["primary"],
                hover_color=COLORS["primary_hover"],
                border_color=COLORS["muted"],
                border_width_unchecked=3,
                border_width_checked=6,
                radiobutton_width=35,
                radiobutton_height=35,
                command=lambda o=opt, idx=i: self.select_option(o, idx),
            )
            radio.place(relx=0.5, rely=0.5, anchor="center")
            card.bind("<Button-1>", lambda e, r=radio: r.invoke())
            self.choice_widgets.append(card)

    def _new_btn_frame(self):
        frame = ctk.CTkFrame(self.q_frame, fg_color="transparent")
        frame.pack(fill="both", expand=True, padx=42, pady=35)
        return frame

    def _should_show_question(self, q):
        cond = q.get("show_if")
        if not cond:
            return True
        target_id, expected_hu = cond
        for entry in self.session["answers"]:
            if entry.get("id") == target_id:
                return _answer_hu(entry.get("answer")) == expected_hu
        return False

    def show_question(self):
        self.btn_frame.destroy()
        self.btn_frame = self._new_btn_frame()

        questions = self.q_data["questions"]
        while self.session["index"] < len(questions) and not self._should_show_question(questions[self.session["index"]]):
            self.session["index"] += 1

        if self.session["index"] >= len(questions):
            self.session["triage"] = evaluate_triage(self.session["answers"])
            self.finish_questionnaire()
            return

        q = questions[self.session["index"]]
        self.selected_option = None
        self.question_label.configure(text=self.tr(q["text"]))
        self.update_footer()

        if q["type"] == "choice":
            self.show_choice_question(q)
        elif q["type"] == "bodymap":
            self.show_image_question(q)
        elif q["type"] == "measurement":
            self.show_measurement_question(q)
        elif q["type"] == "text":
            self.show_text_question(q)
        elif q["type"] == "button":
            self.subtitle_label.grid_remove()
            self.show_button_question(q)

    _last_answer_at = float("-inf")
    def answer(self, value):
        now = time.monotonic()
        if now - self._last_answer_at < ANSWER_GUARD_SECONDS:
            log.info("answer ignored: repeat within %.1f s of the previous answer", ANSWER_GUARD_SECONDS)
            return False
        self._last_answer_at = now

        q = self.q_data["questions"][self.session["index"]]
        if q.get("report", True):
            self.session["answers"].append({
                "id": q.get("id"),
                "keyboard_type": q.get("keyboard_type"),
                "question": q.get("answer_label", q["text"]),
                "answer": value,
            })
        self.session["index"] += 1
        self.show_question()
        return True

    def show_choice_question(self, q):
        if self._is_compact(q):
            self._show_compact_choice(q)
            return

        cols = q.get("layout", {}).get("cols", 1)
        options = q["options"]

        self.choice_var = tk.StringVar(value="")
        self.choice_widgets = []

        rows = (len(options) + cols - 1) // cols
        for r in range(rows):
            self.btn_frame.grid_rowconfigure(r, weight=1)
        for c in range(cols):
            self.btn_frame.grid_columnconfigure(c, weight=1)

        for i, opt in enumerate(options):
            card = ctk.CTkFrame(self.btn_frame, fg_color=COLORS["white"], border_width=1.5,
                                border_color=COLORS["border"], corner_radius=14, height=98)
            card.grid(row=i // cols, column=i % cols, sticky="nsew", padx=8, pady=8)
            card.grid_propagate(False)

            radio = ctk.CTkRadioButton(
                card,
                text=self.tr(opt),
                variable=self.choice_var,
                value=str(i),
                font=FONTS["body"],
                text_color=COLORS["text"],
                fg_color=COLORS["primary"],
                hover_color=COLORS["primary_hover"],
                border_color=COLORS["muted"],
                border_width_unchecked=3,
                border_width_checked=6,
                radiobutton_width=35,
                radiobutton_height=35,
                command=lambda o=opt, idx=i: self.select_option(o, idx),
            )
            radio.pack(fill="both", expand=True, padx=20)
            card.bind("<Button-1>", lambda e, r=radio: r.invoke())
            self.choice_widgets.append(card)

    def select_option(self, option, index):
        self.selected_option = option
        for i, card in enumerate(self.choice_widgets):
            if i == index:
                card.configure(border_color=COLORS["primary"], fg_color=COLORS["primary_light"])
            else:
                card.configure(border_color=COLORS["border"], fg_color=COLORS["white"])
        self.next_button.configure(state="normal")

    def show_image_question(self, q):
        canvas = tk.Canvas(self.btn_frame, highlightthickness=0, bg=COLORS["white"])
        canvas.pack(fill="both", expand=True)

        # Load each image once. Positions and regions in content.py are in image pixels.
        specs = [(spec, Image.open(resource_path(spec["image"]))) for spec in q["images"]]
        self._bodymap_photos = []   # keep references, or Tk drops the images
        self._bodymap_hits = []     # (screen rectangle, region) for click lookup

        canvas.bind("<Configure>", lambda e: self._draw_bodymap(canvas, specs))
        canvas.bind("<Button-1>", self._on_bodymap_click)

    def _draw_bodymap(self, canvas, specs):
        try:
            cw, ch = canvas.winfo_width(), canvas.winfo_height()
        except tk.TclError:
            return                  # canvas already destroyed by a new question
        if cw < 10 or ch < 10:
            return                  # not laid out yet; the next Configure redraws

        # One bounding box around all images, scaled to fit with a small margin.
        left = min(spec["image_position"][0] for spec, _ in specs)
        top = min(spec["image_position"][1] for spec, _ in specs)
        right = max(spec["image_position"][0] + img.width for spec, img in specs)
        bottom = max(spec["image_position"][1] + img.height for spec, img in specs)
        total_w, total_h = right - left, bottom - top

        scale = min(cw / total_w, ch / total_h) * 0.95
        off_x = (cw - total_w * scale) / 2 - left * scale
        off_y = (ch - total_h * scale) / 2 - top * scale

        canvas.delete("all")
        self._bodymap_photos = []
        self._bodymap_hits = []

        for spec, img in specs:
            x, y = spec["image_position"]
            w, h = max(1, round(img.width * scale)), max(1, round(img.height * scale))
            photo = ImageTk.PhotoImage(img.resize((w, h), Image.Resampling.LANCZOS))
            self._bodymap_photos.append(photo)

            sx, sy = off_x + x * scale, off_y + y * scale
            canvas.create_image(sx, sy, anchor="nw", image=photo)

            for region in spec["regions"]:
                x1, y1, x2, y2 = region["rect"]
                rect = (sx + x1 * scale, sy + y1 * scale, sx + x2 * scale, sy + y2 * scale)
                self._bodymap_hits.append((rect, region))

                if SHOW_IMAGE_OVERLAY:
                    canvas.create_rectangle(*rect, outline="red", width=2)
                    canvas.create_text((rect[0] + rect[2]) / 2, (rect[1] + rect[3]) / 2,
                                       text=self.tr(region["name"]),
                                       font=("Arial", 12, "bold"))

    def _on_bodymap_click(self, event):
        for (x1, y1, x2, y2), region in self._bodymap_hits:
            if x1 <= event.x <= x2 and y1 <= event.y <= y2:
                self.answer(region["name"])
                return

    def show_text_question(self, q):
        self.error_label = tk.Label(self.btn_frame, text="", font=("Arial", 20), fg="red")
        self.error_label.pack(pady=10)

        keyboard = VirtualKeyboard(self.btn_frame, language=self.language,
                                   keyboard_type=q["keyboard_type"])
        keyboard.input_buffer = ""

        entry = tk.Entry(self.btn_frame, font=("Arial", 24))

        def entry_focused(event):
            keyboard.entry = event.widget
            keyboard.input_buffer = ""
            if not keyboard.winfo_ismapped():
                keyboard.pack(side="bottom", fill="x")

        entry.bind("<FocusIn>", entry_focused)
        entry.bind("<Key>", lambda e: "break")   # input only through the virtual keyboard
        entry.pack(fill="x", padx=50, pady=30)
        entry.focus_set()

        def submit():
            value = keyboard.get_value().strip()
            problem = validate(q, value)
            if problem is not None:
                self.error_label.configure(text=self.tr(problem))
                return
            self.error_label.configure(text="")
            self.answer(value)

        _action_button(self.btn_frame, self.t("next"), submit).pack(pady=20)

    def show_measurement_question(self, q):
        if SIMULATE_DEVICES:
            self.status = tk.Label(self.btn_frame, text=self.t("measuring"), font=("Arial", 20))
            self.status.pack(pady=20)
            _action_button(
                self.btn_frame,
                self.t("simulated"),
                lambda: self.measure_device(q["device"]),
            ).pack(pady=20)
            return

        if q["device"] != "bp":
            self.show_device_unavailable()
            return

        self.status = tk.Label(self.btn_frame, text=self.t("measuring"), font=("Arial", 20))
        self.status.pack(pady=20)

        self.measuring = True
        if self.timeout_job is not None:
            self.after_cancel(self.timeout_job)
            self.timeout_job = None

        self.measure_queue = queue.Queue()
        self.bp.start(self.measure_queue)
        self.poll_job = self.after(200, self.poll_measurement)

    def measure_device(self, device):
        """Development only: simulated values, used when SIMULATE_DEVICES is True."""
        if device == "thermometer":
            value = round(random.uniform(36.2, 39.5), 1)
        elif device == "pulse":
            value = random.randint(55, 120)
        elif device == "bp":
            sys_bp = random.randint(90, 145)
            dia_bp = random.randint(60, 95)
            pulse = random.randint(60, 115)
            value = bp_answer({
                "nibp_sys": sys_bp,
                "nibp_dia": dia_bp,
                "nibp_mean": round((sys_bp + 2 * dia_bp) / 3),
                "nibp_pulse": pulse,
                "spo2": random.randint(94, 100),
                "spo2_pulse": pulse,
                "measured_at": datetime.now().isoformat(timespec="seconds"),
            })
        else:
            value = None
        self.answer(value)

    def show_device_unavailable(self):
        self.status = tk.Label(
            self.btn_frame,
            text=self.tr({
                "hu": "Az eszköz nem elérhető. Kérjük, szóljon a személyzetnek.",
                "en": "The device is unavailable. Please inform the staff.",
            }),
            font=("Arial", 20),
            wraplength=900,
        )
        self.status.pack(pady=20)

        # The skip is recorded in the PDF so staff can see the measurement was not taken.
        _action_button(
            self.btn_frame,
            "Tovább" if self.language == "hu" else "Next",
            lambda: self.answer({
                "hu": "Nem mért (eszköz nem elérhető)",
                "en": "Not measured (device unavailable)",
            }),
        ).pack(pady=20)

    def show_button_question(self, q):
        """One large button that answers on press. No radio selection, no Tovább."""
        def press():
            button.configure(state="disabled")     # stop a second press while answering
            if not self.answer(q["value"]):
                button.configure(state="normal")   # rejected: the patient can press again

        button = ctk.CTkButton(
            self.btn_frame,
            text=self.tr(q["label"]),
            font=("Arial", 30, "bold"),
            height=110,
            corner_radius=18,
            fg_color=COLORS["primary"],
            hover_color=COLORS["primary_hover"],
            text_color=COLORS["white"],
            command=press,
        )
        button.pack(fill="x", padx=60, pady=40)

    def poll_measurement(self):
        try:
            kind, payload = self.measure_queue.get_nowait()
        except queue.Empty:
            self.poll_job = self.after(200, self.poll_measurement)
            return

        print("poll_measurement: got", kind, payload, flush=True)

        self.poll_job = None
        self.measuring = False
        self.reset_timeout()

        if kind == "ok":
            self.answer(bp_answer(payload))
        else:
            print("poll_measurement: error:", repr(payload), flush=True)
            self.status.configure(text=self.t("measure_failed"))
            _action_button(
                self.btn_frame,
                "Újra" if self.language == "hu" else "Retry",
                self.show_question,
            ).pack(pady=20)
