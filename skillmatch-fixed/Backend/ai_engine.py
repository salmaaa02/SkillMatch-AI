"""
ai_engine.py
------------
Layer 1 : Rule-Based skill extraction & match ratio
Layer 2 : TF-IDF semantic similarity
Layer 4 : Supervised ML prediction (LogisticRegression)
"""

import os
import re
import logging
import joblib
import pandas as pd

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

logger = logging.getLogger(__name__)

# =====================================================
# 1. SKILL EXTRACTION (RULE-BASED NLP)
# =====================================================

KNOWN_SKILLS = [
    "python", "java", "javascript", "typescript", "react", "angular", "vue",
    "fastapi", "flask", "django", "node",
    "sql", "mysql", "postgresql", "mongodb", "redis",
    "docker", "kubernetes", "linux", "git", "github",
    "machine learning", "deep learning", "nlp", "bert",
    "html", "css", "tailwind",
    "tensorflow", "pytorch", "scikit-learn", "pandas", "numpy",
    "aws", "azure", "gcp", "ci/cd", "devops",
    "rest", "graphql", "microservices",
]


def extract_skills_from_text(text: str) -> list:
    """
    Extract technical skills from CV text using keyword matching.
    Returns a list of matched skill strings.
    """
    if not text:
        return []

    normalized = text.lower()
    # Keep alphanumeric + / for ci/cd
    normalized = re.sub(r"[^a-z0-9/\s+#.-]", " ", normalized)
    found = []

    for skill in KNOWN_SKILLS:
        pattern = r"\b" + re.escape(skill) + r"\b"
        if re.search(pattern, normalized):
            found.append(skill)

    return found


# =====================================================
# 2. TF-IDF SEMANTIC SIMILARITY
# =====================================================

def compute_tfidf_similarity(cv_text: str, job_text: str) -> float:
    """
    Compute cosine similarity between CV text and job description using TF-IDF.
    Returns a float in [0, 1].
    """
    if not cv_text or not job_text:
        return 0.0

    try:
        vectorizer = TfidfVectorizer(stop_words="english")
        tfidf_matrix = vectorizer.fit_transform([cv_text, job_text])
        similarity = cosine_similarity(tfidf_matrix[0:1], tfidf_matrix[1:2])[0][0]
        return float(similarity)
    except Exception as e:
        logger.warning(f"TF-IDF similarity failed: {e}")
        return 0.0


# =====================================================
# 3. SKILL MATCH RATIO
# =====================================================

def compute_skill_match_ratio(candidate_source: str, job_skills: str):
    """
    Compute what fraction of required job skills appear in the candidate source.

    candidate_source: can be either:
      - A comma-separated skills string ("python,react,sql")
      - A full CV text ("I worked at ... using Python and React")
    job_skills: comma-separated required skills string

    Returns: (ratio: float, missing_skills: list[str])
    """
    if not candidate_source or not job_skills:
        return 0.0, []

    # Normalize
    normalized_source = candidate_source.lower()

    # Parse required skills from job
    job_list = [s.strip().lower() for s in job_skills.split(",") if s.strip()]
    if not job_list:
        return 0.0, []

    matched = []
    missing = []

    for skill in job_list:
        pattern = r"\b" + re.escape(skill) + r"\b"
        if re.search(pattern, normalized_source):
            matched.append(skill)
        else:
            missing.append(skill)

    ratio = len(matched) / len(job_list)
    return ratio, missing


# =====================================================
# 4. SUPERVISED ML MODEL (LOGISTIC REGRESSION)
# =====================================================

MODEL_PATH = os.path.join(os.path.dirname(__file__), "ml_training", "hiring_model.pkl")

_hiring_model = None


def _load_model():
    global _hiring_model
    if _hiring_model is not None:
        return _hiring_model
    if os.path.exists(MODEL_PATH):
        try:
            _hiring_model = joblib.load(MODEL_PATH)
            logger.info("Hiring ML model loaded.")
        except Exception as e:
            logger.warning(f"Could not load hiring model: {e}")
    return _hiring_model


def predict_hiring_probability(features: dict) -> float:
    """
    Predict hiring probability using trained ML model.
    features must contain: skill_match_ratio, experience_years, projects_count,
                           certifications_count, soft_skill_score, tfidf_score
    Returns float in [0, 1], or 0.0 if model unavailable.
    """
    model = _load_model()
    if model is None:
        return 0.0

    try:
        df = pd.DataFrame([features])
        # Ensure column order matches training data
        expected_cols = [
            "skill_match_ratio", "experience_years", "projects_count",
            "certifications_count", "soft_skill_score", "tfidf_score"
        ]
        df = df.reindex(columns=expected_cols, fill_value=0.0)
        probability = model.predict_proba(df)[0][1]
        return round(float(probability), 3)
    except Exception as e:
        logger.warning(f"ML prediction failed: {e}")
        return 0.0
