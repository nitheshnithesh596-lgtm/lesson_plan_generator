# 📚 AI Lesson Plan Generator

An AI-powered web app that generates complete, structured lesson plans for teachers using the Gemini API, Streamlit, and a 3-step prompt chain.

---

## Features

- 3-step prompt chain: objectives → activities → assessment
- Teaching style selector: Formal, Interactive, Story-based
- Downloadable PDF and JSON exports
- Prompt strategy evaluation: zero-shot vs few-shot vs chain-of-thought
- Multi-page Streamlit app with evaluation dashboard

---

## Quickstart (5 minutes)

### 1. Clone / download the project

```bash
cd lesson_plan_generator
```

### 2. Create a virtual environment

```bash
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Add your Gemini API key

```bash
cp .env.example .env
# Open .env and replace "your_gemini_api_key_here" with your actual key
# Get a free key at: https://aistudio.google.com/app/apikey
```

### 5. Run the app

```bash
streamlit run app.py
```

The app opens at http://localhost:8501

---

## Project Structure

```
lesson_plan_generator/
├── app.py                    # Main Streamlit app
├── pipeline.py               # 3-step Gemini prompt chain
├── pdf_export.py             # FPDF2 PDF generation
├── requirements.txt
├── .env.example              # Copy to .env and add your key
├── pages/
│   ├── 1_📁_Sample_Outputs.py   # Browse saved outputs
│   └── 2_📊_Evaluation.py       # Prompt comparison dashboard
├── evaluation/
│   └── evaluate_prompts.py   # Run prompt evaluation (10 inputs × 3 strategies)
└── outputs/                  # Auto-saved JSON lesson plans
```

---

## Running the Prompt Evaluation

```bash
python evaluation/evaluate_prompts.py
```

This runs all 10 test inputs through zero-shot, few-shot, and chain-of-thought prompting, scores each output on completeness, relevance, and clarity, and saves results to `evaluation/results.csv`.

View the results in the Streamlit app under the **Evaluation** page.

---

## Deploying to Streamlit Cloud (Free)

1. Push this folder to a public GitHub repository
2. Go to https://share.streamlit.io
3. Connect your repo, set the main file to `app.py`
4. Add `GEMINI_API_KEY` in the **Secrets** section (Settings → Secrets)

---

## Tech Stack

| Component | Library |
|-----------|---------|
| LLM | Gemini 1.5 Flash (free tier) |
| Frontend | Streamlit |
| PDF Export | FPDF2 |
| Evaluation | Pandas |
| Env vars | python-dotenv |

---

## Prompt Chain Architecture

```
Teacher Input (subject, grade, duration, style)
        │
        ▼
  Step 1: Learning Objectives
  Prompt → Gemini → JSON {learning_objectives, metadata, vocabulary}
        │
        ▼ (pass Step 1 output as context)
  Step 2: Timed Activities
  Prompt → Gemini → JSON {activities[{time_slot, name, description, method}]}
        │
        ▼ (pass Step 1 + Step 2 as context)
  Step 3: Assessment + Rubric
  Prompt → Gemini → JSON {assessment{questions, rubric}, teacher_notes}
        │
        ▼
  Merged Final Plan → Streamlit UI + PDF Export
```

---

Made for the Learn Depth 2-week internship programme.
