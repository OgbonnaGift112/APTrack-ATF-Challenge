import uuid
import streamlit as st
from pypdf import PdfReader
from ai.rag_engine import evaluate_candidate_with_rag, get_available_institutions, load_policy_records
from core.storage import (
    WORKFLOW_STAGES,
    get_applications,
    get_audit_logs,
    save_application,
    update_application_stage,
)


def _extract_uploaded_text(uploaded_files) -> str:
    chunks = []
    for f in uploaded_files:
        if f.name.lower().endswith(".pdf"):
            reader = PdfReader(f)
            text = "\n".join(page.extract_text() or "" for page in reader.pages[:5])
            chunks.append(f"--- FILE: {f.name} ---\n{text[:3000]}")
        else:
            chunks.append(f"--- FILE: {f.name} (Image/Scan attached) ---")
    return "\n\n".join(chunks)


def render_applicant_view():
    st.subheader("Applicant Portal — Submit & Pre-Screen Dossier")
    records = load_policy_records()
    institutions = get_available_institutions(records) or [
        "University of Ibadan",
        "Ahmadu Bello University, Zaria",
        "University of Port Harcourt",
        "National Universities Commission (NUC)",
    ]

    with st.form("applicant_form"):
        col1, col2 = st.columns(2)
        with col1:
            applicant_name = st.text_input("Full Name", value="Dr. Chinedu Okafor")
            institution = st.selectbox("Institution Policy Framework", institutions)
            application_type = st.selectbox("Application Type", ["Promotion", "Appointment", "Upgrading", "Confirmation"])
        with col2:
            staff_category = st.selectbox("Staff Category", ["Academic teaching staff", "Library", "Senior non-teaching staff"])
            current_rank = st.selectbox("Current Rank", ["Graduate Assistant", "Assistant Lecturer", "Lecturer II", "Lecturer I", "Senior Lecturer", "Reader"])
            target_rank = st.selectbox("Target Rank", ["Assistant Lecturer", "Lecturer II", "Lecturer I", "Senior Lecturer", "Reader", "Professor"])

        candidate_summary = st.text_area(
            "Candidate Profile / Key Metrics (Qualifications, Years in Rank, Confirmation Status, Publications, Conferences)",
            value="Confirmed Lecturer I since Oct 2022 (4 years in rank). Holds PhD (2021). 12 peer-reviewed journal articles (7 international), 2 international conferences attended.",
            height=110,
        )
        uploaded_files = st.file_uploader(
            "Upload Supporting Dossier (CV, Degree/PhD Certificates, Appointment/Confirmation Letters, Publications)",
            type=["pdf", "png", "jpg", "jpeg"],
            accept_multiple_files=True,
        )
        submitted = st.form_submit_button("Run AI Policy Pre-Screening & Submit")

    if submitted:
        doc_names = [f.name for f in uploaded_files] if uploaded_files else []
        extracted_text = _extract_uploaded_text(uploaded_files) if uploaded_files else ""
        combined_profile = f"{candidate_summary}\n\n{extracted_text}".strip()

        with st.spinner("Retrieving institution policy clauses and running advisory check..."):
            result = evaluate_candidate_with_rag(
                institution=institution,
                application_type=application_type,
                staff_category=staff_category,
                current_rank=current_rank,
                target_rank=target_rank,
                candidate_summary=combined_profile,
                uploaded_docs=doc_names,
            )

        app_id = f"APP-{uuid.uuid4().hex[:6].upper()}"
        save_application({
            "app_id": app_id,
            "applicant_name": applicant_name,
            "institution": institution,
            "application_type": application_type,
            "staff_category": staff_category,
            "current_rank": current_rank,
            "target_rank": target_rank,
            "uploaded_docs": doc_names,
            "stage": "AI Screened",
            "ai_report": result["report"],
            "citations": result["citations"],
            "retrieved_ids": result["retrieved_ids"],
            "notes": [],
        })
        st.success(f"Dossier **{app_id}** submitted and pre-screened!")
        st.markdown(result["report"])
        with st.expander("View Exact Policy Citations"):
            st.markdown(result["citations"])


def render_reviewer_view(role_name: str, expected_stage: str, next_stage: str):
    st.subheader(f"{role_name} Workspace")
    apps = get_applications()
    if not apps:
        st.info("No applications submitted yet. Switch to **Applicant** in the sidebar to submit a test dossier.")
        return

    for app in apps:
        with st.expander(f"{app['app_id']} | {app['applicant_name']} — {app['current_rank']} → {app['target_rank']} [{app['stage']}]", expanded=True):
            st.caption(f"Institution: {app['institution']} | Type: {app['application_type']} | Files: {', '.join(app['uploaded_docs']) or 'None'}")
            st.markdown(app["ai_report"])
            if app.get("notes"):
                st.markdown("**Review History:**")
                for n in app["notes"]:
                    st.write(f"- `{n['timestamp']}` **{n['role']}**: {n['note']}")

            note = st.text_input(f"{role_name} Verification Note", key=f"note_{role_name}_{app['app_id']}")
            if st.button(f"Endorse & Forward to {next_stage}", key=f"btn_{role_name}_{app['app_id']}"):
                update_application_stage(app["app_id"], next_stage, role_name, note or f"Endorsed by {role_name}")
                st.rerun()


def render_audit_log_view():
    st.subheader("Immutable Audit Trail")
    logs = get_audit_logs()
    if not logs:
        st.info("No audit events recorded yet.")
        return
    st.dataframe(logs[::-1], use_container_width=True)