"""
Core logic for the ATS Resume Parser & Candidate Matcher.
This used to live behind a FastAPI server (main.py). It's extracted here as
plain functions so the Streamlit app can call it directly in-process --
Streamlit Community Cloud only runs a single process, so a separate
FastAPI server on another port isn't reachable there.
"""
import json
import os
import pickle
import re
import pdfplumber
import docx
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.feature_extraction.text import TfidfVectorizer

MODEL_PATH = os.path.join(os.path.dirname(__file__), "model.pkl")
DB_FILE = os.path.join(os.path.dirname(__file__), "candidates.json")

COMMON_SKILLS = [
    "python", "fastapi", "machine learning", "data science", "sql",
    "docker", "kubernetes", "aws", "java", "react", "javascript",
    "html", "css", "git", "rest api", "pandas", "scikit-learn"
]

TRAIN_CORPUS = [
    "Python FastAPI Machine Learning Data Science SQL REST API Docker Scikit-learn",
    "Java Spring Boot Microservices MySQL Kubernetes AWS Cloud Software Engineer",
    "React Node.js HTML CSS JavaScript Web Development Frontend Backend Fullstack",
    "Project Management Agile Scrum Jira Communication Leadership Stakeholder"
]


def load_vectorizer():
    """Load model.pkl, training and saving one on the fly if it's missing
    (e.g. first run on a fresh Streamlit Cloud instance)."""
    if os.path.exists(MODEL_PATH):
        with open(MODEL_PATH, "rb") as f:
            return pickle.load(f)

    vectorizer = TfidfVectorizer(stop_words="english")
    vectorizer.fit(TRAIN_CORPUS)
    with open(MODEL_PATH, "wb") as f:
        pickle.dump(vectorizer, f)
    return vectorizer


def load_db():
    if not os.path.exists(DB_FILE):
        return {}
    with open(DB_FILE, "r") as f:
        try:
            return json.load(f)
        except json.JSONDecodeError:
            return {}


def save_db(data):
    with open(DB_FILE, "w") as f:
        json.dump(data, f, indent=4)


def extract_text_from_uploaded_file(uploaded_file) -> str:
    """uploaded_file is a Streamlit UploadedFile (file-like, has .name)."""
    text = ""
    filename = uploaded_file.name.lower()

    if filename.endswith(".pdf"):
        with pdfplumber.open(uploaded_file) as pdf:
            for page in pdf.pages:
                extracted = page.extract_text()
                if extracted:
                    text += extracted + " "
    elif filename.endswith(".docx"):
        doc = docx.Document(uploaded_file)
        text = " ".join([p.text for p in doc.paragraphs])
    elif filename.endswith(".txt"):
        text = uploaded_file.getvalue().decode("utf-8")
    else:
        raise ValueError("Unsupported file format. Upload PDF, DOCX, or TXT.")

    return text.strip()


def parse_skills_and_info(text: str):
    email_match = re.search(r"[\w\.-]+@[\w\.-]+\.\w+", text)
    email = email_match.group(0) if email_match else "N/A"

    found_skills = [
        skill for skill in COMMON_SKILLS
        if re.search(r"\b" + re.escape(skill) + r"\b", text.lower())
    ]

    return {"email": email, "extracted_skills": found_skills}


def parse_and_score(candidate_id: str, name: str, job_description: str, uploaded_file) -> dict:
    vectorizer = load_vectorizer()

    resume_text = extract_text_from_uploaded_file(uploaded_file)
    parsed_info = parse_skills_and_info(resume_text)

    tfidf_matrix = vectorizer.transform([resume_text, job_description])
    match_score = round(
        float(cosine_similarity(tfidf_matrix[0:1], tfidf_matrix[1:2])[0][0]) * 100, 2
    )

    record = {
        "candidate_id": candidate_id,
        "name": name,
        "email": parsed_info["email"],
        "extracted_skills": parsed_info["extracted_skills"],
        "ats_match_score": match_score,
        "raw_text_snippet": resume_text[:200] + "..."
    }

    db = load_db()
    db[candidate_id] = record
    save_db(db)

    return record
