"""Streamlit Community Cloud entry point for the educator review app.

Streamlit Cloud cannot handle spaces in paths ("learning path maths"), so
this file and requirements.txt live at the repository root. It simply runs
learning path maths/kt_phase3_feedback/educator_study_app.py.
Main file path on Streamlit Cloud: educator_review_app.py
"""
import runpy
import sys
from pathlib import Path

APP_DIR = Path(__file__).resolve().parent / "learning path maths" / "kt_phase3_feedback"
if str(APP_DIR) not in sys.path:
    sys.path.insert(0, str(APP_DIR))

runpy.run_path(str(APP_DIR / "educator_study_app.py"), run_name="__main__")
