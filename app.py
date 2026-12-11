import streamlit as st
from dotenv import load_dotenv
from ui.views import render_applicant_view, render_audit_log_view, render_reviewer_view

load_dotenv()

st.set_page_config(page_title="AscendAI | Academic Appointment & Promotion Tracker", layout="wide")

st.title("🎓 AscendAI — AI-Enabled Appointment & Promotion Tracking System")
st.caption("Nigerian University of Technology and Management (NUTM) | Team Amazing Grace — ATF AI Challenge")

role = st.sidebar.radio(
    "Active User Role (Prototype Switcher)",
    [
        "Applicant",
        "Head of Department (HoD)",
        "HR / Registry",
        "Appointments & Promotions Committee",
        "Audit Log",
    ],
)

st.sidebar.markdown("---")
st.sidebar.info(
    "**Governance Guardrail:** AscendAI provides policy-grounded advisory screening only. "
    "Final decisions belong exclusively to authorized university committees."
)

if role == "Applicant":
    render_applicant_view()
elif role == "Head of Department (HoD)":
    render_reviewer_view("Head of Department (HoD)", "AI Screened", "HoD Reviewed")
elif role == "HR / Registry":
    render_reviewer_view("HR / Registry", "HoD Reviewed", "HR Verified")
elif role == "Appointments & Promotions Committee":
    render_reviewer_view("Appointments & Promotions Committee", "HR Verified", "Committee Ready")
elif role == "Audit Log":
    render_audit_log_view()