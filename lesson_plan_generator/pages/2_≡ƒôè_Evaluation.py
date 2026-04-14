"""
pages/2_📊_Evaluation.py — View prompt comparison results in Streamlit.
Run evaluation first: python evaluation/evaluate_prompts.py
"""

import streamlit as st
import pandas as pd
import os

st.set_page_config(page_title="Prompt Evaluation", page_icon="📊", layout="wide")
st.title("📊 Prompt Strategy Evaluation")
st.markdown("Comparison of **zero-shot**, **few-shot**, and **chain-of-thought** prompting across 10 test inputs.")

results_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "evaluation", "results.csv")

if not os.path.exists(results_path):
    st.warning("No results found. Run the evaluation script first:")
    st.code("python evaluation/evaluate_prompts.py", language="bash")
    st.stop()

df = pd.read_csv(results_path)

# ── Summary metrics ───────────────────────────────────────────────────────────
st.subheader("Average Scores by Strategy (out of 5 per criterion, 15 total)")
summary = df.groupby("strategy")[["completeness_5", "relevance_5", "clarity_5", "total_15"]].mean().round(2)
summary.columns = ["Completeness /5", "Relevance /5", "Clarity /5", "Total /15"]
summary = summary.sort_values("Total /15", ascending=False)

c1, c2, c3 = st.columns(3)
for i, (strategy, row) in enumerate(summary.iterrows()):
    col = [c1, c2, c3][i]
    with col:
        label = strategy.replace("_", " ").title()
        st.metric(f"🥇 {label}" if i == 0 else label, f"{row['Total /15']:.2f} / 15")
        st.caption(f"Completeness: {row['Completeness /5']} · Relevance: {row['Relevance /5']} · Clarity: {row['Clarity /5']}")

st.divider()
st.dataframe(summary, use_container_width=True)

# ── Full results table ────────────────────────────────────────────────────────
st.subheader("Full Results Table")
st.dataframe(df, use_container_width=True)

# ── Bar chart ─────────────────────────────────────────────────────────────────
st.subheader("Total Score by Input (grouped by strategy)")
chart_data = df.pivot_table(index="input_id", columns="strategy", values="total_15")
st.bar_chart(chart_data)

# ── Download ──────────────────────────────────────────────────────────────────
st.download_button(
    "📥 Download Results CSV",
    df.to_csv(index=False),
    file_name="prompt_evaluation_results.csv",
    mime="text/csv",
)
