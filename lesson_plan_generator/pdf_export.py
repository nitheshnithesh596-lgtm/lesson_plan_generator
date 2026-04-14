"""
pdf_export.py — Generate a formatted, print-ready PDF from a lesson plan dict.
Uses FPDF2. Keep formatting simple — functionality over design.
"""

from fpdf import FPDF
from io import BytesIO
import datetime


class LessonPlanPDF(FPDF):
    def __init__(self, plan: dict):
        super().__init__()
        self.plan = plan
        self.meta = plan.get("metadata", {})

    def header(self):
        self.set_font("Helvetica", "B", 14)
        self.set_text_color(30, 80, 160)
        self.cell(0, 10, "AI Lesson Plan Generator", ln=True, align="C")
        self.set_font("Helvetica", "", 9)
        self.set_text_color(120, 120, 120)
        self.cell(0, 6, f"Generated on {datetime.date.today().strftime('%B %d, %Y')}", ln=True, align="C")
        self.ln(4)
        self.set_draw_color(30, 80, 160)
        self.set_line_width(0.5)
        self.line(10, self.get_y(), 200, self.get_y())
        self.ln(4)

    def footer(self):
        self.set_y(-15)
        self.set_font("Helvetica", "I", 8)
        self.set_text_color(150, 150, 150)
        self.cell(0, 10, f"Page {self.page_no()}", align="C")

    def section_title(self, title: str):
        self.ln(4)
        self.set_font("Helvetica", "B", 12)
        self.set_fill_color(235, 242, 255)
        self.set_text_color(20, 60, 140)
        self.cell(0, 8, f"  {title}", ln=True, fill=True)
        self.ln(2)
        self.set_text_color(0, 0, 0)

    def body_text(self, text: str, indent: int = 0):
        self.set_font("Helvetica", "", 10)
        self.set_text_color(40, 40, 40)
        self.set_x(10 + indent)
        self.multi_cell(0, 6, str(text))
        self.ln(1)

    def bullet(self, text: str, indent: int = 4):
        self.set_font("Helvetica", "", 10)
        self.set_text_color(40, 40, 40)
        self.set_x(10 + indent)
        self.multi_cell(0, 6, f"• {text}")


def generate_pdf(plan: dict) -> bytes:
    pdf = LessonPlanPDF(plan)
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()

    meta = plan.get("metadata", {})

    # ── Metadata box ─────────────────────────────────────────────────────────
    pdf.set_font("Helvetica", "B", 11)
    pdf.set_fill_color(245, 248, 255)
    pdf.set_draw_color(200, 210, 240)
    pdf.set_line_width(0.3)

    details = [
        ("Subject", meta.get("subject", "—")),
        ("Grade", meta.get("grade", "—")),
        ("Topic", meta.get("topic", "—")),
        ("Duration", meta.get("duration", "—")),
        ("Teaching Style", meta.get("teaching_style", "—")),
    ]
    col_w = 45
    row_h = 7
    for label, value in details:
        pdf.set_font("Helvetica", "B", 9)
        pdf.set_text_color(80, 80, 80)
        pdf.cell(col_w, row_h, label + ":", border=0)
        pdf.set_font("Helvetica", "", 10)
        pdf.set_text_color(20, 20, 20)
        pdf.cell(0, row_h, value, border=0, ln=True)
    pdf.ln(4)

    # ── Prerequisites & vocabulary ───────────────────────────────────────────
    prereqs = plan.get("prerequisite_knowledge", [])
    vocab = plan.get("key_vocabulary", [])

    if prereqs:
        pdf.section_title("Prerequisite Knowledge")
        for p in prereqs:
            pdf.bullet(p)
        pdf.ln(2)

    if vocab:
        pdf.section_title("Key Vocabulary")
        pdf.body_text(", ".join(vocab))

    # ── Learning objectives ───────────────────────────────────────────────────
    objectives = plan.get("learning_objectives", [])
    if objectives:
        pdf.section_title("Learning Objectives")
        for i, obj in enumerate(objectives, 1):
            pdf.bullet(f"{i}. {obj}")
        pdf.ln(2)

    # ── Timed activities ─────────────────────────────────────────────────────
    activities = plan.get("activities", [])
    if activities:
        pdf.section_title("Timed Activity Plan")
        for act in activities:
            pdf.set_font("Helvetica", "B", 10)
            pdf.set_text_color(30, 80, 160)
            pdf.cell(0, 7,
                     f"[{act.get('time_slot', '')}]  {act.get('activity_name', '')}",
                     ln=True)
            pdf.set_text_color(40, 40, 40)
            pdf.set_font("Helvetica", "", 10)
            pdf.set_x(14)
            pdf.multi_cell(0, 6, act.get("description", ""))
            if act.get("method"):
                pdf.set_x(14)
                pdf.set_font("Helvetica", "I", 9)
                pdf.multi_cell(0, 5, f"Method: {act['method']}")
            if act.get("materials"):
                pdf.set_x(14)
                pdf.set_font("Helvetica", "I", 9)
                pdf.multi_cell(0, 5, f"Materials: {', '.join(act['materials'])}")
            pdf.ln(3)

    # ── Assessment questions ──────────────────────────────────────────────────
    assessment = plan.get("assessment", {})
    questions = assessment.get("questions", [])
    if questions:
        pdf.section_title("Assessment Questions")
        for i, q in enumerate(questions, 1):
            pdf.set_font("Helvetica", "B", 10)
            pdf.set_text_color(20, 20, 20)
            pdf.set_x(10)
            pdf.multi_cell(0, 6,
                f"Q{i} [{q.get('type','').replace('_',' ').title()}]"
                f"  ({q.get('marks', 0)} marks)  [{q.get('difficulty','').upper()}]")
            pdf.set_font("Helvetica", "", 10)
            pdf.set_x(14)
            pdf.multi_cell(0, 6, q.get("question", ""))
            pdf.set_font("Helvetica", "I", 9)
            pdf.set_text_color(80, 120, 60)
            pdf.set_x(14)
            pdf.multi_cell(0, 5, f"Expected: {q.get('expected_answer', '')}")
            pdf.set_text_color(40, 40, 40)
            pdf.ln(2)

    # ── Rubric ────────────────────────────────────────────────────────────────
    rubric = assessment.get("rubric", [])
    if rubric:
        pdf.section_title("Grading Rubric")
        col_widths = [50, 35, 35, 35, 35]
        headers = ["Criterion", "Excellent (4)", "Good (3)", "Developing (2)", "Beginning (1)"]

        pdf.set_font("Helvetica", "B", 8)
        pdf.set_fill_color(210, 225, 255)
        pdf.set_text_color(20, 20, 80)
        for w, h in zip(col_widths, headers):
            pdf.cell(w, 7, h, border=1, fill=True)
        pdf.ln()

        pdf.set_font("Helvetica", "", 8)
        pdf.set_text_color(30, 30, 30)
        fill = False
        for row in rubric:
            pdf.set_fill_color(245, 248, 255) if fill else pdf.set_fill_color(255, 255, 255)
            vals = [
                row.get("criterion", ""),
                row.get("excellent_4", ""),
                row.get("good_3", ""),
                row.get("developing_2", ""),
                row.get("beginning_1", ""),
            ]
            # Find max lines needed
            max_h = 1
            for v, w in zip(vals, col_widths):
                lines = pdf.get_string_width(str(v)) / (w - 2) + 1
                max_h = max(max_h, int(lines))
            cell_h = max(8, max_h * 5)

            x_start = pdf.get_x()
            y_start = pdf.get_y()
            for i, (v, w) in enumerate(zip(vals, col_widths)):
                pdf.set_xy(x_start + sum(col_widths[:i]), y_start)
                pdf.multi_cell(w, 5, str(v), border=1, fill=True)
            pdf.set_xy(x_start, y_start + cell_h)
            fill = not fill
        pdf.ln(4)

    # ── Teacher notes ─────────────────────────────────────────────────────────
    teacher_notes = plan.get("teacher_notes", "")
    if teacher_notes:
        pdf.section_title("Teacher Notes")
        pdf.body_text(teacher_notes)

    # ── Output as bytes ───────────────────────────────────────────────────────
    buf = BytesIO()
    buf.write(pdf.output())
    return buf.getvalue()
