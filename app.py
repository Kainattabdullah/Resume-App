import streamlit as st
from resume_core import parse_and_score, load_db

st.set_page_config(page_title="ATS Resume Optimizer", layout="wide")
st.title("📄 ATS Resume Parser & Candidate Matcher")

tab1, tab2, tab3 = st.tabs(["📤 Upload & Score", "📋 View All Candidates", "🔍 Search Candidate"])

# TAB 1: UPLOAD & SCORE
with tab1:
    st.header("Upload Resume & Compare with Job Description")

    col1, col2 = st.columns(2)
    with col1:
        candidate_id = st.text_input("Candidate ID", value="CAND101")
        name = st.text_input("Candidate Name", value="John Doe")
        uploaded_file = st.file_uploader("Upload Resume (PDF, DOCX, TXT)", type=["pdf", "docx", "txt"])

    with col2:
        job_description = st.text_area(
            "Target Job Description",
            value="Looking for a Python Developer with experience in FastAPI, Docker, SQL, and Machine Learning.",
            height=180
        )

    if st.button("Parse & Score Resume"):
        if uploaded_file is None:
            st.warning("Please upload a resume file.")
        else:
            try:
                result = parse_and_score(candidate_id, name, job_description, uploaded_file)
                st.success("✅ Resume Parsed and Saved Successfully!")
                st.metric("ATS Match Score", f"{result['ats_match_score']}%")
                st.write(f"**Email:** {result['email']}")
                st.write("**Extracted Skills:**", result['extracted_skills'])
            except ValueError as e:
                st.error(str(e))
            except Exception as e:
                st.error(f"Something went wrong while processing the resume: {e}")

# TAB 2: VIEW ALL
with tab2:
    st.header("Saved Candidate Database")
    if st.button("Refresh List"):
        st.json(load_db())

# TAB 3: SEARCH
with tab3:
    st.header("Search Candidate Record")
    search_id = st.text_input("Enter Candidate ID", value="CAND101")
    if st.button("Search"):
        db = load_db()
        if search_id in db:
            st.json(db[search_id])
        else:
            st.error("Candidate ID not found.")
