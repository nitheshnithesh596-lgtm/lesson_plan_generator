import streamlit as st
import json
import os
from pipeline import run_pipeline
from pdf_export import generate_pdf
import pandas as pd

st.set_page_config(
    page_title="AI Lesson Plan Generator",
    page_icon="📚",
    layout="wide"
)

st.title("📚 AI Lesson Plan Generator")
st.markdown("Generate complete, structured lesson plans in seconds using AI.")

# ── Sidebar inputs ──────────────────────────────────────────────────────────
with st.sidebar:
    st.header("Lesson Details")

    subject = st.selectbox(
        "Subject",
        ["Mathematics", "Science", "English", "History", "Geography",
         "Physics", "Chemistry", "Biology", "Art", "Physical Education",
         "Computer Science", "Music", "Other"]
    )
    if subject == "Other":
        subject = st.text_input("Enter subject name")

    grade = st.selectbox(
        "Grade / Year",
        ["Grade 1", "Grade 2", "Grade 3", "Grade 4", "Grade 5",
         "Grade 6", "Grade 7", "Grade 8", "Grade 9", "Grade 10",
         "Grade 11", "Grade 12", "College / University"]
    )

    duration = st.selectbox(
        "Lesson Duration",
        ["30 minutes", "45 minutes", "60 minutes", "75 minutes", "90 minutes"]
    )

    teaching_style = st.selectbox(
        "Teaching Style",
        ["Formal", "Interactive", "Story-based"]
    )

    topic = st.text_input(
        "Specific Topic (optional)",
        placeholder="e.g. Pythagoras theorem, Photosynthesis…"
    )

    num_students = st.slider("Number of Students", 5, 60, 30)

    st.divider()
    generate_btn = st.button("✨ Generate Lesson Plan", type="primary", use_container_width=True)

# ── Main area ───────────────────────────────────────────────────────────────
if generate_btn:
    if not os.getenv("GEMINI_API_KEY"):
        st.error("❌ GEMINI_API_KEY not found. Please add it to your .env file.")
        st.stop()

    inputs = {
        "subject": subject,
        "grade": grade,
        "duration": duration,
        "teaching_style": teaching_style,
        "topic": topic if topic else subject,
        "num_students": num_students,
    }

    progress = st.progress(0, text="Starting pipeline…")
    plan, step_outputs = run_pipeline(inputs, progress_bar=progress)

    if plan is None:
        st.error("Something went wrong generating the plan. Check your API key and try again.")
        st.stop()

    st.success("✅ Lesson plan generated!")

    col1, col2 = st.columns([2, 1])

    with col1:
        st.subheader("📋 Lesson Overview")
        meta = plan.get("metadata", {})
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Subject", meta.get("subject", subject))
        c2.metric("Grade", meta.get("grade", grade))
        c3.metric("Duration", meta.get("duration", duration))
        c4.metric("Style", meta.get("teaching_style", teaching_style))

        st.divider()
        st.subheader("🎯 Learning Objectives")
        for i, obj in enumerate(plan.get("learning_objectives", []), 1):
            st.markdown(f"**{i}.** {obj}")

        st.divider()
        st.subheader("⏱️ Timed Activity Plan")
        for act in plan.get("activities", []):
            with st.expander(f"🕐 {act.get('time_slot', '')} — {act.get('activity_name', '')}"):
                st.markdown(f"**Description:** {act.get('description', '')}")
                st.markdown(f"**Method:** {act.get('method', '')}")
                if act.get("materials"):
                    st.markdown(f"**Materials:** {', '.join(act['materials'])}")

        st.divider()
        st.subheader("📝 Assessment Questions")
        for i, q in enumerate(plan.get("assessment", {}).get("questions", []), 1):
            with st.expander(f"Q{i}: {str(q.get('question',''))[:80]}…"):
                st.markdown(f"**Question:** {q.get('question', '')}")
                st.markdown(f"**Type:** {q.get('type', '')}")
                st.markdown(f"**Expected answer:** {q.get('expected_answer', '')}")
                st.markdown(f"**Marks:** {q.get('marks', '')}")

        rubric = plan.get("assessment", {}).get("rubric", [])
        if rubric:
            st.divider()
            st.subheader("📊 Grading Rubric")
            st.dataframe(pd.DataFrame(rubric), use_container_width=True)

    with col2:
        st.subheader("🔍 Pipeline Steps (JSON)")
        with st.expander("Step 1 — Learning Objectives"):
            st.json(step_outputs.get("step1", {}))
        with st.expander("Step 2 — Activities"):
            st.json(step_outputs.get("step2", {}))
        with st.expander("Step 3 — Assessment"):
            st.json(step_outputs.get("step3", {}))

        st.divider()
        st.subheader("📥 Export")
        pdf_bytes = generate_pdf(plan)
        fname = f"lesson_{subject.replace(' ','_')}_{grade.replace(' ','_')}"
        st.download_button("📄 Download PDF", pdf_bytes,
                           file_name=f"{fname}.pdf", mime="application/pdf",
                           use_container_width=True)
        st.download_button("📋 Download JSON", json.dumps(plan, indent=2),
                           file_name=f"{fname}.json", mime="application/json",
                           use_container_width=True)

        if plan.get("teacher_notes"):
            st.divider()
            st.subheader("🗒️ Teacher Notes")
            st.info(plan["teacher_notes"])

else:
    st.info("👈 Fill in the lesson details in the sidebar and click **Generate Lesson Plan**.")
    st.markdown("---")
    st.markdown("### How it works")
    c1, c2, c3 = st.columns(3)
    with c1:
        st.markdown("**Step 1 — Objectives**\nGenerates clear, measurable learning objectives for the grade and subject.")
    with c2:
        st.markdown("**Step 2 — Activities**\nBuilds a timed activity block using the objectives as context.")
    with c3:
        st.markdown("**Step 3 — Assessment**\nCreates questions and a grading rubric aligned to the objectives.")
