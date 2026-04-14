"""
pages/1_📁_Sample_Outputs.py — Browse saved JSON outputs.
"""

import streamlit as st
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from pdf_export import generate_pdf

st.set_page_config(page_title="Sample Outputs", page_icon="📁", layout="wide")
st.title("📁 Sample Outputs")
st.markdown("Browse previously generated lesson plans saved as JSON.")

outputs_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "outputs")
files = [f for f in os.listdir(outputs_dir) if f.endswith(".json")] if os.path.exists(outputs_dir) else []

if not files:
    st.info("No saved outputs yet. Generate a lesson plan from the main page — JSON outputs are auto-saved here.")
    st.stop()

selected = st.selectbox("Select a saved lesson plan", files)
fpath = os.path.join(outputs_dir, selected)

with open(fpath) as f:
    plan = json.load(f)

st.json(plan)

pdf_bytes = generate_pdf(plan)
st.download_button("📄 Download as PDF", pdf_bytes,
                   file_name=selected.replace(".json", ".pdf"),
                   mime="application/pdf")
