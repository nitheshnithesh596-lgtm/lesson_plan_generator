"""
pipeline.py — 3-step prompt chain for lesson plan generation.
Each step produces validated JSON before passing context to the next.
"""

import os
import json
import time
import google.generativeai as genai
from dotenv import load_dotenv

load_dotenv()
genai.configure(api_key=os.getenv("GEMINI_API_KEY"))

MODEL = "gemini-1.5-flash"


def call_gemini(prompt: str, retries: int = 3) -> dict | None:
    """Call Gemini API and return parsed JSON. Retries on failure."""
    model = genai.GenerativeModel(
        MODEL,
        generation_config=genai.types.GenerationConfig(
            response_mime_type="application/json",
            temperature=0.7,
        ),
    )
    for attempt in range(retries):
        try:
            response = model.generate_content(prompt)
            text = response.text.strip()
            # Strip markdown code fences if present
            if text.startswith("```"):
                text = text.split("```")[1]
                if text.startswith("json"):
                    text = text[4:]
            return json.loads(text)
        except json.JSONDecodeError as e:
            print(f"JSON parse error (attempt {attempt+1}): {e}")
            time.sleep(1)
        except Exception as e:
            print(f"API error (attempt {attempt+1}): {e}")
            time.sleep(2)
    return None


# ── Step 1 — Learning Objectives ────────────────────────────────────────────
STEP1_PROMPT = """
You are an expert curriculum designer. Generate learning objectives for the following lesson.

INPUT:
- Subject: {subject}
- Grade: {grade}
- Topic: {topic}
- Duration: {duration}
- Teaching Style: {teaching_style}
- Number of Students: {num_students}

Return ONLY valid JSON in this exact format, no other text:
{{
  "metadata": {{
    "subject": "{subject}",
    "grade": "{grade}",
    "topic": "{topic}",
    "duration": "{duration}",
    "teaching_style": "{teaching_style}"
  }},
  "learning_objectives": [
    "By the end of this lesson, students will be able to...",
    "Students will demonstrate understanding of...",
    "Students will apply..."
  ],
  "prerequisite_knowledge": ["concept 1", "concept 2"],
  "key_vocabulary": ["term1", "term2", "term3"]
}}

Generate 3-5 specific, measurable learning objectives using Bloom's taxonomy verbs.
Adjust complexity for {grade} level.
Tone should match {teaching_style} teaching style.
"""


# ── Step 2 — Timed Activities ────────────────────────────────────────────────
STEP2_PROMPT = """
You are an expert lesson planner. Design a timed activity plan for the following lesson.

CONTEXT FROM STEP 1:
{step1_json}

ADDITIONAL INPUTS:
- Duration: {duration}
- Teaching Style: {teaching_style}
- Number of Students: {num_students}

TEACHING STYLE GUIDELINES:
- Formal: structured lectures, note-taking, Q&A, textbook exercises
- Interactive: group work, discussions, hands-on experiments, peer teaching
- Story-based: narratives, analogies, role-play, real-world scenarios

Return ONLY valid JSON in this exact format, no other text:
{{
  "activities": [
    {{
      "time_slot": "0-5 min",
      "activity_name": "Activity name",
      "description": "Detailed description of what happens",
      "method": "Teaching method used",
      "materials": ["material 1", "material 2"],
      "learning_objectives_covered": [0]
    }}
  ],
  "total_minutes": 45
}}

The activities must:
1. Fill exactly {duration} with no gaps
2. Start with a hook/warm-up (5 min)
3. End with a wrap-up/closure (5 min)
4. Have a clear main activity block in between
5. Match the {teaching_style} teaching style throughout
"""


# ── Step 3 — Assessment ──────────────────────────────────────────────────────
STEP3_PROMPT = """
You are an expert assessment designer. Create assessment questions and a grading rubric.

CONTEXT FROM STEP 1 (objectives):
{step1_json}

CONTEXT FROM STEP 2 (activities):
{step2_json}

Return ONLY valid JSON in this exact format, no other text:
{{
  "assessment": {{
    "questions": [
      {{
        "question": "Full question text here",
        "type": "multiple_choice | short_answer | true_false | problem_solving",
        "expected_answer": "The correct answer or key points",
        "marks": 2,
        "difficulty": "easy | medium | hard",
        "objective_covered": 0
      }}
    ],
    "rubric": [
      {{
        "criterion": "Understanding of core concept",
        "excellent_4": "Demonstrates complete understanding...",
        "good_3": "Shows adequate understanding...",
        "developing_2": "Shows partial understanding...",
        "beginning_1": "Shows limited understanding..."
      }}
    ],
    "total_marks": 20
  }},
  "teacher_notes": "Any special instructions or differentiation tips for the teacher."
}}

Generate:
- 5 assessment questions (mix of types, varying difficulty)
- 3 rubric criteria aligned to the main learning objectives
- Practical teacher notes for differentiation
"""


def run_pipeline(inputs: dict, progress_bar=None) -> tuple[dict | None, dict]:
    """
    Run the 3-step prompt chain.
    Returns (final_plan, step_outputs_dict).
    """
    step_outputs = {}

    # ── Step 1 ──────────────────────────────────────────────────────────────
    if progress_bar:
        progress_bar.progress(5, text="Step 1/3 — Generating learning objectives…")

    prompt1 = STEP1_PROMPT.format(**inputs)
    step1 = call_gemini(prompt1)
    if step1 is None:
        return None, step_outputs
    step_outputs["step1"] = step1

    if progress_bar:
        progress_bar.progress(35, text="Step 2/3 — Building timed activity plan…")

    # ── Step 2 ──────────────────────────────────────────────────────────────
    prompt2 = STEP2_PROMPT.format(
        step1_json=json.dumps(step1, indent=2),
        duration=inputs["duration"],
        teaching_style=inputs["teaching_style"],
        num_students=inputs["num_students"],
    )
    step2 = call_gemini(prompt2)
    if step2 is None:
        return None, step_outputs
    step_outputs["step2"] = step2

    if progress_bar:
        progress_bar.progress(65, text="Step 3/3 — Creating assessment & rubric…")

    # ── Step 3 ──────────────────────────────────────────────────────────────
    prompt3 = STEP3_PROMPT.format(
        step1_json=json.dumps(step1, indent=2),
        step2_json=json.dumps(step2, indent=2),
    )
    step3 = call_gemini(prompt3)
    if step3 is None:
        return None, step_outputs
    step_outputs["step3"] = step3

    if progress_bar:
        progress_bar.progress(95, text="Assembling final plan…")

    # ── Merge all steps into one plan ────────────────────────────────────────
    final_plan = {
        **step1,
        **step2,
        **step3,
    }

    if progress_bar:
        progress_bar.progress(100, text="Done!")

    return final_plan, step_outputs
