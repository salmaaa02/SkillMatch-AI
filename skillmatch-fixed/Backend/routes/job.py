from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from database import get_db
import models

from ai_engine import (
    compute_skill_match_ratio,
    compute_tfidf_similarity,
    extract_skills_from_text,
    predict_hiring_probability,
)

from ai_engine_bert import compute_bert_similarity
from utils.recommendations import get_recommendations

router = APIRouter(prefix="/jobs", tags=["Jobs"])


@router.post("/create")
def create_job(
    title: str,
    required_skills: str,
    db: Session = Depends(get_db)
):
    """
    Create a new job posting.
    required_skills: comma-separated string
    """
    job = models.Job(
        title=title,
        required_skills=required_skills.lower()
    )
    db.add(job)
    db.commit()
    db.refresh(job)

    return {
        "message": "Job created successfully",
        "job_id": job.id,
        "title": job.title,
        "required_skills": job.required_skills
    }


@router.get("/")
def list_jobs(db: Session = Depends(get_db)):
    """Return all jobs (needed by MatchPage dropdowns)."""
    jobs = db.query(models.Job).all()
    return [
        {"id": j.id, "title": j.title, "required_skills": j.required_skills}
        for j in jobs
    ]


@router.get("/match")
def match_job(
    candidate_id: int,
    job_id: int,
    db: Session = Depends(get_db)
):
    candidate = db.query(models.Candidate).filter(
        models.Candidate.id == candidate_id
    ).first()

    job = db.query(models.Job).filter(
        models.Job.id == job_id
    ).first()

    if not candidate or not job:
        raise HTTPException(status_code=404, detail="Candidate or Job not found")

    # ── Guard against None ────────────────────────────────────────────────────
    technical_skills = candidate.technical_skills or ""
    cv_text = candidate.cv_text or ""

    # Extract skills from CV on-the-fly if none stored yet
    if not technical_skills.strip() and cv_text.strip():
        extracted = extract_skills_from_text(cv_text)
        technical_skills = ",".join(extracted)
        # Persist for next time
        candidate.technical_skills = technical_skills
        db.commit()

    # ── Layer 1 – Rule-based skill ratio ─────────────────────────────────────
    # Use technical_skills list; fall back to full CV text for richer matching
    skills_source = technical_skills if technical_skills.strip() else cv_text
    skill_match_ratio, missing_skills = compute_skill_match_ratio(
        skills_source,
        job.required_skills
    )

    # ── Layer 2 – TF-IDF semantic similarity ─────────────────────────────────
    tfidf_similarity = compute_tfidf_similarity(
        cv_text or technical_skills,
        job.required_skills
    )

    # ── Layer 3 – BERT semantic similarity ───────────────────────────────────
    bert_similarity = compute_bert_similarity(
        cv_text or technical_skills,
        job.required_skills
    )

    # ── Layer 4 – Supervised ML model ────────────────────────────────────────
    # FIX: was computing manually; now uses the trained LogisticRegression model
    # The model expects: skill_match_ratio, experience_years, projects_count,
    #                    certifications_count, soft_skill_score, tfidf_score
    ml_features = {
        "skill_match_ratio": skill_match_ratio,
        "experience_years": float(candidate.experience_years or 0.0),
        "projects_count": 0,          # not yet captured in candidate profile
        "certifications_count": 0,    # not yet captured in candidate profile
        "soft_skill_score": float(candidate.soft_skill_score or 3.0),
        "tfidf_score": tfidf_similarity,
    }
    ml_probability = predict_hiring_probability(ml_features)

    # ── Score fusion (weighted) ───────────────────────────────────────────────
    # If ML model unavailable (returns 0.0), fall back to pure formula
    if ml_probability > 0.0:
        hiring_probability = round(
            0.30 * skill_match_ratio +
            0.15 * tfidf_similarity +
            0.25 * bert_similarity +
            0.30 * ml_probability,
            3
        )
    else:
        hiring_probability = round(
            0.50 * skill_match_ratio +
            0.20 * tfidf_similarity +
            0.30 * bert_similarity,
            3
        )

    return {
        "candidate_id": candidate.id,
        "job_id": job.id,
        "skill_match_ratio": round(skill_match_ratio, 3),
        "tfidf_similarity": round(tfidf_similarity, 3),
        "bert_similarity": round(bert_similarity, 3),
        "ml_probability": round(ml_probability, 3),
        "hiring_probability": hiring_probability,
        "missing_skills": missing_skills,
        "recommendations": get_recommendations(missing_skills, hiring_probability)
    }
