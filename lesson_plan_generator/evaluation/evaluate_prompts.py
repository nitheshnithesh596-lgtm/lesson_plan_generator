"""
evaluation/evaluate_prompts.py
Compare zero-shot vs few-shot vs chain-of-thought prompting across 10 inputs.
Run: python evaluation/evaluate_prompts.py
Results saved to evaluation/results.csv
"""

import os
import sys
import json
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

import pandas as pd
import google.generativeai as genai
from dotenv import load_dotenv

load_dotenv()
genai.configure(api_key=os.getenv("GEMINI_API_KEY"))

MODEL = "gemini-1.5-flash"

# ── 10 test inputs ────────────────────────────────────────────────────────────
TEST_INPUTS = [
    {"subject": "Mathematics", "grade": "Grade 5", "topic": "Fractions", "duration": "45 minutes", "teaching_style": "Formal"},
    {"subject": "Science", "grade": "Grade 7", "topic": "Photosynthesis", "duration": "60 minutes", "teaching_style": "Interactive"},
    {"subject": "English", "grade": "Grade 9", "topic": "Shakespeare Sonnets", "duration": "45 minutes", "teaching_style": "Story-based"},
    {"subject": "History", "grade": "Grade 8", "topic": "World War II Causes", "duration": "60 minutes", "teaching_style": "Interactive"},
    {"subject": "Physics", "grade": "Grade 11", "topic": "Newton's Laws of Motion", "duration": "90 minutes", "teaching_style": "Formal"},
    {"subject": "Biology", "grade": "Grade 10", "topic": "Cell Division", "duration": "60 minutes", "teaching_style": "Formal"},
    {"subject": "Computer Science", "grade": "Grade 12", "topic": "Sorting Algorithms", "duration": "75 minutes", "teaching_style": "Interactive"},
    {"subject": "Geography", "grade": "Grade 6", "topic": "Climate Zones", "duration": "45 minutes", "teaching_style": "Story-based"},
    {"subject": "Chemistry", "grade": "Grade 10", "topic": "Chemical Bonding", "duration": "60 minutes", "teaching_style": "Formal"},
    {"subject": "Mathematics", "grade": "Grade 8", "topic": "Quadratic Equations", "duration": "45 minutes", "teaching_style": "Interactive"},
]

# ── Prompt templates ──────────────────────────────────────────────────────────

def zero_shot_prompt(inp):
    return f"""
Generate a lesson plan for a {inp['grade']} {inp['subject']} class on {inp['topic']}.
Duration: {inp['duration']}. Teaching style: {inp['teaching_style']}.

Return JSON with: learning_objectives (list), activities (list with time_slot, activity_name, description), 
assessment_questions (list of 3 questions).
"""

def few_shot_prompt(inp):
    return f"""
Generate a lesson plan for a {inp['grade']} {inp['subject']} class on {inp['topic']}.
Duration: {inp['duration']}. Teaching style: {inp['teaching_style']}.

Here are two examples of good lesson plans:

EXAMPLE 1 (Grade 5 Math, Fractions, 45 min, Formal):
{{
  "learning_objectives": [
    "Students will be able to identify equivalent fractions",
    "Students will compare fractions using <, >, ="
  ],
  "activities": [
    {{"time_slot": "0-5 min", "activity_name": "Warm-up", "description": "Review prior fraction knowledge with 3 quick oral questions."}},
    {{"time_slot": "5-25 min", "activity_name": "Concept Introduction", "description": "Teacher explains equivalent fractions using fraction bars on the board."}},
    {{"time_slot": "25-40 min", "activity_name": "Practice", "description": "Students complete 10 textbook problems independently."}},
    {{"time_slot": "40-45 min", "activity_name": "Exit Ticket", "description": "Students write one equivalent fraction pair on a sticky note."}}
  ],
  "assessment_questions": [
    {{"question": "Is 2/4 equivalent to 1/2? Explain.", "type": "short_answer"}},
    {{"question": "Which is greater: 3/5 or 2/3?", "type": "problem_solving"}},
    {{"question": "Write two fractions equivalent to 3/6.", "type": "short_answer"}}
  ]
}}

EXAMPLE 2 (Grade 7 Science, Photosynthesis, 60 min, Interactive):
{{
  "learning_objectives": [
    "Students will explain the inputs and outputs of photosynthesis",
    "Students will design a simple experiment to test light intensity on plant growth"
  ],
  "activities": [
    {{"time_slot": "0-5 min", "activity_name": "Hook", "description": "Show a time-lapse video of a plant growing toward light."}},
    {{"time_slot": "5-20 min", "activity_name": "Think-Pair-Share", "description": "Students discuss what plants need to survive before formal instruction."}},
    {{"time_slot": "20-45 min", "activity_name": "Lab Activity", "description": "Groups measure oxygen bubbles from aquatic plants under different light conditions."}},
    {{"time_slot": "45-55 min", "activity_name": "Group Debrief", "description": "Each group shares findings; teacher synthesises the photosynthesis equation."}},
    {{"time_slot": "55-60 min", "activity_name": "Wrap-up", "description": "Students write the photosynthesis equation from memory."}}
  ],
  "assessment_questions": [
    {{"question": "Write the word equation for photosynthesis.", "type": "short_answer"}},
    {{"question": "What would happen to a plant kept in total darkness for 2 weeks?", "type": "short_answer"}},
    {{"question": "Design an experiment to test whether CO2 affects photosynthesis rate.", "type": "problem_solving"}}
  ]
}}

Now generate a lesson plan for the given input following the same JSON structure.
"""

def chain_of_thought_prompt(inp):
    return f"""
Generate a lesson plan for a {inp['grade']} {inp['subject']} class on {inp['topic']}.
Duration: {inp['duration']}. Teaching style: {inp['teaching_style']}.

Think step by step:

Step 1: What are the 2-3 most important concepts a {inp['grade']} student must understand about {inp['topic']}?
Step 2: What misconceptions do students commonly have about {inp['topic']}? How should the activities address them?
Step 3: Given {inp['duration']} and {inp['teaching_style']} style, what's the best sequence of activities?
Step 4: What assessment would accurately measure understanding of the objectives?

After this reasoning, output ONLY a JSON object with:
- learning_objectives: list of 3 clear objectives
- activities: list with time_slot, activity_name, description for each activity
- assessment_questions: list of 3 questions with type field
"""


def call_gemini(prompt: str) -> str:
    model = genai.GenerativeModel(MODEL)
    try:
        response = model.generate_content(prompt)
        return response.text
    except Exception as e:
        return f"ERROR: {e}"


def score_output(output: str, inp: dict) -> dict:
    """
    Manual rubric scoring (automated approximation).
    Completeness: does it have objectives, activities, questions?
    Relevance: does it mention the topic/subject?
    Clarity: length and structure quality.
    Returns scores out of 5 each.
    """
    text = output.lower()
    topic_lower = inp["topic"].lower()
    subject_lower = inp["subject"].lower()

    # Completeness (0-5): check for key sections
    completeness = 0
    if "learning_objectives" in text or "objectives" in text:
        completeness += 2
    if "activities" in text or "activity" in text:
        completeness += 2
    if "assessment" in text or "question" in text:
        completeness += 1

    # Relevance (0-5): topic and subject mentions
    relevance = 0
    topic_words = topic_lower.split()
    mentions = sum(1 for w in topic_words if w in text)
    relevance += min(3, mentions)
    if subject_lower in text:
        relevance += 2

    # Clarity (0-5): JSON parseable + length
    clarity = 0
    try:
        clean = output.strip()
        if clean.startswith("```"):
            clean = clean.split("```")[1]
            if clean.startswith("json"):
                clean = clean[4:]
        json.loads(clean)
        clarity += 3  # parseable JSON
    except:
        pass
    if 200 < len(output) < 5000:
        clarity += 2
    elif len(output) >= 200:
        clarity += 1

    return {
        "completeness": completeness,
        "relevance": relevance,
        "clarity": clarity,
        "total": completeness + relevance + clarity,
    }


def run_evaluation():
    results = []
    total = len(TEST_INPUTS) * 3
    done = 0

    for i, inp in enumerate(TEST_INPUTS):
        print(f"\n[{i+1}/10] {inp['subject']} — {inp['topic']}")

        for strategy, prompt_fn in [
            ("zero_shot", zero_shot_prompt),
            ("few_shot", few_shot_prompt),
            ("chain_of_thought", chain_of_thought_prompt),
        ]:
            print(f"  → {strategy}…", end=" ", flush=True)
            prompt = prompt_fn(inp)
            output = call_gemini(prompt)
            scores = score_output(output, inp)
            print(f"total={scores['total']}/15")

            results.append({
                "input_id": i + 1,
                "subject": inp["subject"],
                "grade": inp["grade"],
                "topic": inp["topic"],
                "duration": inp["duration"],
                "teaching_style": inp["teaching_style"],
                "strategy": strategy,
                "completeness_5": scores["completeness"],
                "relevance_5": scores["relevance"],
                "clarity_5": scores["clarity"],
                "total_15": scores["total"],
                "output_length": len(output),
            })

            done += 1
            time.sleep(1)  # Rate limit

    df = pd.DataFrame(results)
    out_path = os.path.join(os.path.dirname(__file__), "results.csv")
    df.to_csv(out_path, index=False)
    print(f"\n✅ Results saved to {out_path}")

    # Summary
    print("\n── Summary by strategy ──────────────────────────────")
    summary = df.groupby("strategy")[["completeness_5", "relevance_5", "clarity_5", "total_15"]].mean().round(2)
    print(summary.to_string())
    return df


if __name__ == "__main__":
    run_evaluation()
