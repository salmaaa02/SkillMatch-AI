"""
routes/linkedin.py
LinkedIn OAuth 2.0 integration for SkillMatch AI
-------------------------------------------------
Flow:
  1. Frontend redirects user to LinkedIn authorization URL  ->  GET /linkedin/auth-url
  2. LinkedIn redirects back with ?code=...               ->  GET /linkedin/callback
  3. We exchange the code for an access_token             (internal)
  4. We fetch profile + skills from LinkedIn API          (internal)
  5. We upsert a Candidate row and return candidate_id    ->  response JSON

Required env variables (add to .env):
  LINKEDIN_CLIENT_ID=your_client_id
  LINKEDIN_CLIENT_SECRET=your_client_secret
  LINKEDIN_REDIRECT_URI=http://localhost:8000/linkedin/callback
"""

import os
import httpx

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

import models
from database import get_db
from ai_engine import extract_skills_from_text
from utils.linkedin_parser import parse_linkedin_profile

router = APIRouter(prefix="/linkedin", tags=["LinkedIn"])

# ── Config ────────────────────────────────────────────────────────────────────

CLIENT_ID     = os.getenv("LINKEDIN_CLIENT_ID", "")
CLIENT_SECRET = os.getenv("LINKEDIN_CLIENT_SECRET", "")
REDIRECT_URI  = os.getenv("LINKEDIN_REDIRECT_URI", "http://localhost:8000/linkedin/callback")

LINKEDIN_AUTH_URL  = "https://www.linkedin.com/oauth/v2/authorization"
LINKEDIN_TOKEN_URL = "https://www.linkedin.com/oauth/v2/accessToken"
LINKEDIN_ME_URL    = "https://api.linkedin.com/v2/userinfo"

SCOPES = "openid profile email"


# ── Step 1 – give the frontend the URL to redirect the user to ────────────────

@router.get("/auth-url")
def get_auth_url():
    """
    Returns the LinkedIn authorization URL.
    Frontend should redirect the user to this URL.
    """
    if not CLIENT_ID:
        raise HTTPException(
            status_code=500,
            detail="LINKEDIN_CLIENT_ID not configured. Add it to your .env file."
        )

    url = (
        f"{LINKEDIN_AUTH_URL}"
        f"?response_type=code"
        f"&client_id={CLIENT_ID}"
        f"&redirect_uri={REDIRECT_URI}"
        f"&scope={SCOPES.replace(' ', '%20')}"
        f"&state=skillmatch_linkedin_oauth"
    )
    return {"auth_url": url}


# ── Step 2 – LinkedIn redirects here with ?code= ──────────────────────────────

@router.get("/callback")
async def linkedin_callback(
    code: str,
    state: str | None = None,
    db: Session = Depends(get_db),
):
    """
    LinkedIn redirects the user here after authorization.
    We exchange the code for an access token, fetch profile data,
    then upsert a Candidate row.

    Returns: { candidate_id, full_name, email, skills, message }
    """

    # ── 1. Exchange code -> access_token ──────────────────────────────────────
    access_token = await _exchange_code_for_token(code)

    # ── 2. Fetch LinkedIn profile (OpenID Connect userinfo) ──────────────────
    raw_profile = await _fetch_linkedin_profile(access_token)

    # ── 3. Parse into our internal structure ─────────────────────────────────
    profile = parse_linkedin_profile(raw_profile)

    # ── 4. Build a rich text blob so BERT + TF-IDF have good material ────────
    profile_text = _build_profile_text(profile)

    # ── 5. Extract skills from the text ───────────────────────────────────────
    extracted_skills = extract_skills_from_text(profile_text)

    # ── 6. Upsert Candidate (update if email already exists) ─────────────────
    candidate = db.query(models.Candidate).filter(
        models.Candidate.email == profile["email"]
    ).first()

    if candidate:
        candidate.full_name        = profile["full_name"]
        candidate.cv_text          = profile_text
        candidate.technical_skills = ",".join(extracted_skills)
        if candidate.experience_years == 0.0 and profile["experience_years"] > 0:
            candidate.experience_years = profile["experience_years"]
        db.commit()
        db.refresh(candidate)
        message = "LinkedIn profile merged with existing account."
    else:
        candidate = models.Candidate(
            full_name        = profile["full_name"],
            email            = profile["email"],
            experience_years = profile["experience_years"],
            cv_text          = profile_text,
            technical_skills = ",".join(extracted_skills),
            soft_skill_score = 3.0,
        )
        try:
            db.add(candidate)
            db.commit()
            db.refresh(candidate)
            message = "Candidate created from LinkedIn profile."
        except IntegrityError:
            db.rollback()
            raise HTTPException(status_code=400, detail="Email already exists.")

    return {
        "message":      message,
        "candidate_id": candidate.id,
        "full_name":    candidate.full_name,
        "email":        candidate.email,
        "skills":       extracted_skills,
        "source":       "linkedin",
    }


# ── Step 3 (alternative) – accept a raw access_token via JSON body ────────────
# FIX: was receiving access_token as a query param, now properly as JSON body

class TokenRequest(BaseModel):
    access_token: str


@router.post("/import-token")
async def import_from_token(
    body: TokenRequest,
    db: Session = Depends(get_db),
):
    """
    If the frontend already has a LinkedIn access token
    (e.g. via LinkedIn JavaScript SDK), call this endpoint directly.

    Body (JSON): { "access_token": "<token>" }
    """
    raw_profile      = await _fetch_linkedin_profile(body.access_token)
    profile          = parse_linkedin_profile(raw_profile)
    profile_text     = _build_profile_text(profile)
    extracted_skills = extract_skills_from_text(profile_text)

    candidate = db.query(models.Candidate).filter(
        models.Candidate.email == profile["email"]
    ).first()

    if not candidate:
        candidate = models.Candidate(
            full_name        = profile["full_name"],
            email            = profile["email"],
            experience_years = profile["experience_years"],
            cv_text          = profile_text,
            technical_skills = ",".join(extracted_skills),
            soft_skill_score = 3.0,
        )
        db.add(candidate)
        db.commit()
        db.refresh(candidate)

    return {
        "candidate_id": candidate.id,
        "full_name":    candidate.full_name,
        "email":        candidate.email,
        "skills":       extracted_skills,
        "source":       "linkedin",
    }


# ── Internal helpers ──────────────────────────────────────────────────────────

async def _exchange_code_for_token(code: str) -> str:
    """Exchange an OAuth authorization code for a LinkedIn access token."""
    async with httpx.AsyncClient() as client:
        response = await client.post(
            LINKEDIN_TOKEN_URL,
            data={
                "grant_type":    "authorization_code",
                "code":          code,
                "redirect_uri":  REDIRECT_URI,
                "client_id":     CLIENT_ID,
                "client_secret": CLIENT_SECRET,
            },
            headers={"Content-Type": "application/x-www-form-urlencoded"},
            timeout=10.0,
        )

    if response.status_code != 200:
        raise HTTPException(
            status_code=502,
            detail=f"LinkedIn token exchange failed: {response.text}"
        )

    data  = response.json()
    token = data.get("access_token")
    if not token:
        raise HTTPException(status_code=502, detail="No access_token in LinkedIn response.")
    return token


async def _fetch_linkedin_profile(access_token: str) -> dict:
    """Fetch the authenticated user's profile from LinkedIn OpenID Connect."""
    headers = {"Authorization": f"Bearer {access_token}"}

    async with httpx.AsyncClient() as client:
        response = await client.get(
            LINKEDIN_ME_URL,
            headers=headers,
            timeout=10.0,
        )

    if response.status_code != 200:
        raise HTTPException(
            status_code=502,
            detail=f"LinkedIn profile fetch failed: {response.text}"
        )

    return response.json()


def _build_profile_text(profile: dict) -> str:
    """
    Concatenate all profile fields into a single text blob.
    This text is fed to BERT + TF-IDF for richer semantic matching.
    """
    parts = [
        profile.get("full_name", ""),
        profile.get("headline", ""),
        profile.get("summary", ""),
        " ".join(profile.get("skills", [])),
        " ".join(
            f"{exp.get('title', '')} {exp.get('company', '')} {exp.get('description', '')}"
            for exp in profile.get("positions", [])
        ),
        " ".join(
            f"{edu.get('degree', '')} {edu.get('field', '')} {edu.get('school', '')}"
            for edu in profile.get("education", [])
        ),
    ]
    return "\n".join(p for p in parts if p.strip())
