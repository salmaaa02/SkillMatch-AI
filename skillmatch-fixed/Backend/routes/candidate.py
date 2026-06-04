from fastapi import APIRouter, UploadFile, File, Depends, HTTPException, Form
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
import pdfplumber
import models
from database import get_db
from ai_engine import extract_skills_from_text

router = APIRouter(prefix="/candidates", tags=["Candidates"])


@router.post("/upload-cv")
def upload_cv(
    full_name: str = Form(...),
    email: str = Form(...),
    experience_years: float = Form(...),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are allowed")

    # ── Extract text from PDF ──────────────────────────────────────────────
    cv_text = ""
    try:
        with pdfplumber.open(file.file) as pdf:
            for page in pdf.pages:
                text = page.extract_text()
                if text:
                    cv_text += text + "\n"
    except Exception as exc:
        raise HTTPException(
            status_code=400,
            detail=f"Failed to read PDF content: {exc}"
        )

    if not cv_text.strip():
        raise HTTPException(status_code=400, detail="Could not extract text from CV")

    # ── FIX: extract skills immediately at upload time ─────────────────────
    extracted_skills = extract_skills_from_text(cv_text)

    candidate = models.Candidate(
        full_name=full_name,
        email=email,
        experience_years=experience_years,
        cv_text=cv_text,
        technical_skills=",".join(extracted_skills),  # FIX: was always ""
        soft_skill_score=0.0
    )

    try:
        db.add(candidate)
        db.commit()
        db.refresh(candidate)
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=400, detail="Email already exists")

    return {
        "message": "CV uploaded successfully",
        "candidate_id": candidate.id,
        "extracted_skills": extracted_skills,   # helpful for frontend feedback
    }


@router.get("/")
def list_candidates(db: Session = Depends(get_db)):
    """Return all candidates (needed by MatchPage dropdowns)."""
    candidates = db.query(models.Candidate).all()
    return [
        {
            "id": c.id,
            "full_name": c.full_name,
            "email": c.email,
            "experience_years": c.experience_years,
            "technical_skills": c.technical_skills.split(",") if c.technical_skills else [],
            "soft_skill_score": c.soft_skill_score,
        }
        for c in candidates
    ]
