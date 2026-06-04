"""
routes/linkedin.py
LinkedIn OAuth 2.0 integration for SkillMatch AI
"""

import os
import httpx
import logging

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import RedirectResponse
from pydantic import BaseModel
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

import models
from database import get_db
from ai_engine import extract_skills_from_text
from utils.linkedin_parser import parse_linkedin_profile

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/linkedin", tags=["LinkedIn"])

CLIENT_ID     = os.getenv("LINKEDIN_CLIENT_ID", "")
CLIENT_SECRET = os.getenv("LINKEDIN_CLIENT_SECRET", "")
REDIRECT_URI  = os.getenv("LINKEDIN_REDIRECT_URI", "http://localhost:8000/linkedin/callback")
FRONTEND_URL  = os.getenv("FRONTEND_URL", "http://localhost:5173")

LINKEDIN_AUTH_URL  = "https://www.linkedin.com/oauth/v2/authorization"
LINKEDIN_TOKEN_URL = "https://www.linkedin.com/oauth/v2/accessToken"
LINKEDIN_ME_URL    = "https://api.linkedin.com/v2/userinfo"

SCOPES = "openid profile email"


@router.get("/auth-url")
def get_auth_url():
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


@router.get("/callback")
async def linkedin_callback(
    code: str = None,
    state: str = None,
    error: str = None,
    error_description: str = None,
    db: Session = Depends(get_db),
):
    """
    LinkedIn redirects here after authorization.
    On success → redirect to frontend with candidate_id.
    On error   → redirect to frontend with error message.
    """

    # ── LinkedIn returned an error ────────────────────────────────────────
    if error:
        logger.warning(f"LinkedIn OAuth error: {error} – {error_description}")
        return RedirectResponse(
            url=f"{FRONTEND_URL}?linkedin_error={error_description or error}"
        )

    if not code:
        return RedirectResponse(
            url=f"{FRONTEND_URL}?linkedin_error=No+authorization+code+received"
        )

    try:
        # 1. Exchange code → access_token
        access_token = await _exchange_code_for_token(code)

        # 2. Fetch LinkedIn profile
        raw_profile = await _fetch_linkedin_profile(access_token)

        # 3. Parse profile
        profile = parse_linkedin_profile(raw_profile)

        # 4. Build text blob for AI
        profile_text = _build_profile_text(profile)

        # 5. Extract skills
        extracted_skills = extract_skills_from_text(profile_text)

        # 6. Upsert candidate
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
            message = "merged"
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
                message = "created"
            except IntegrityError:
                db.rollback()
                # Race condition — fetch existing
                candidate = db.query(models.Candidate).filter(
                    models.Candidate.email == profile["email"]
                ).first()
                message = "existing"

        # 7. Redirect back to frontend with success
        return RedirectResponse(
            url=f"{FRONTEND_URL}?linkedin_candidate_id={candidate.id}&linkedin_status={message}"
        )

    except HTTPException as e:
        logger.error(f"LinkedIn callback HTTPException: {e.detail}")
        return RedirectResponse(
            url=f"{FRONTEND_URL}?linkedin_error={e.detail}"
        )
    except Exception as e:
        logger.exception(f"LinkedIn callback unexpected error: {e}")
        return RedirectResponse(
            url=f"{FRONTEND_URL}?linkedin_error=Internal+error+during+LinkedIn+import"
        )


class TokenRequest(BaseModel):
    access_token: str


@router.post("/import-token")
async def import_from_token(
    body: TokenRequest,
    db: Session = Depends(get_db),
):
    try:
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
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.exception(f"import-token error: {e}")
        raise HTTPException(status_code=500, detail=f"LinkedIn import failed: {str(e)}")


# ── Internal helpers ──────────────────────────────────────────────────────────

async def _exchange_code_for_token(code: str) -> str:
    async with httpx.AsyncClient(timeout=15.0) as client:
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
    async with httpx.AsyncClient(timeout=15.0) as client:
        response = await client.get(
            LINKEDIN_ME_URL,
            headers={"Authorization": f"Bearer {access_token}"},
        )

    if response.status_code != 200:
        raise HTTPException(
            status_code=502,
            detail=f"LinkedIn profile fetch failed ({response.status_code}): {response.text}"
        )

    return response.json()


def _build_profile_text(profile: dict) -> str:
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


@router.get("/debug-config")
def debug_config():
    """
    DEV ONLY: verify that LinkedIn env vars are loaded.
    Remove this endpoint before going to production.
    """
    return {
        "client_id_set":     bool(CLIENT_ID),
        "client_id_preview": CLIENT_ID[:6] + "..." if CLIENT_ID else "NOT SET",
        "secret_set":        bool(CLIENT_SECRET),
        "redirect_uri":      REDIRECT_URI,
        "frontend_url":      FRONTEND_URL,
    }
