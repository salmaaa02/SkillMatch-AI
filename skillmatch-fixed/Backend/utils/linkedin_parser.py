"""
utils/linkedin_parser.py
------------------------
Normalises the raw JSON from LinkedIn's OpenID Connect /userinfo endpoint
into a flat dict that our Candidate model understands.

LinkedIn OpenID Connect userinfo fields (standard claims):
  sub, name, given_name, family_name, email, email_verified,
  picture, locale, updated_at

LinkedIn-specific extensions (when r_liteprofile scope is granted):
  headline, vanityName, ...

NOTE: The full LinkedIn REST API (v2/people) returns richer data
(positions, education, skills) but requires a LinkedIn Partner Program
approval for production. For the demo/school project, we work with the
OpenID Connect userinfo endpoint which is available to all apps.
"""

import re


def parse_linkedin_profile(raw: dict) -> dict:
    """
    Convert raw LinkedIn OpenID userinfo response to SkillMatch internal format.

    Returns a dict with keys:
        full_name, email, headline, summary,
        skills (list[str]), positions (list[dict]),
        education (list[dict]), experience_years (float)
    """
    full_name = raw.get("name") or (
        f"{raw.get('given_name', '')} {raw.get('family_name', '')}".strip()
    )

    email = raw.get("email", "")
    if not email:
        # Fallback: generate a placeholder email from the LinkedIn sub (user ID)
        sub = raw.get("sub", "unknown")
        email = f"linkedin_{sub}@skillmatch.local"

    headline  = raw.get("headline", "")
    summary   = raw.get("summary", "")

    # Skills: LinkedIn doesn't return skills via OpenID Connect.
    # If you have Partner API access, you'd call /v2/skillsV2 instead.
    # Here we extract skills from the headline + summary text as a fallback.
    skills = _extract_skills_from_headline(headline) + _extract_skills_from_headline(summary)
    skills = list(dict.fromkeys(skills))   # deduplicate, preserve order

    # Positions / experience (not available via OpenID Connect — placeholder)
    positions = raw.get("positions", {}).get("values", [])
    positions_parsed = [
        {
            "title":       pos.get("title", ""),
            "company":     pos.get("company", {}).get("name", ""),
            "description": pos.get("summary", ""),
            "start_year":  pos.get("startDate", {}).get("year"),
            "end_year":    pos.get("endDate", {}).get("year"),   # None = current
        }
        for pos in positions
    ]

    # Education (same — placeholder for Partner API)
    education = raw.get("educations", {}).get("values", [])
    education_parsed = [
        {
            "school":  edu.get("schoolName", ""),
            "degree":  edu.get("degree", ""),
            "field":   edu.get("fieldOfStudy", ""),
        }
        for edu in education
    ]

    # Estimate years of experience from positions
    experience_years = _estimate_experience_years(positions_parsed)

    return {
        "full_name":       full_name,
        "email":           email,
        "headline":        headline,
        "summary":         summary,
        "skills":          skills,
        "positions":       positions_parsed,
        "education":       education_parsed,
        "experience_years": experience_years,
        "profile_picture": raw.get("picture", ""),
    }


# ── Helpers ───────────────────────────────────────────────────────────────────

# Tech skills we can detect in free text (headline, summary)
TECH_KEYWORDS = [
    "python", "java", "javascript", "typescript", "react", "angular", "vue",
    "node", "fastapi", "flask", "django", "spring", "sql", "postgresql",
    "mysql", "mongodb", "redis", "docker", "kubernetes", "git", "linux",
    "machine learning", "deep learning", "nlp", "bert", "tensorflow",
    "pytorch", "scikit-learn", "data science", "mlops", "devops",
    "html", "css", "rest", "graphql", "aws", "azure", "gcp",
    "ci/cd", "github actions", "terraform", "spark", "kafka",
]


def _extract_skills_from_headline(text: str) -> list:
    if not text:
        return []
    normalized = text.lower()
    found = []
    for skill in TECH_KEYWORDS:
        pattern = r"\b" + re.escape(skill) + r"\b"
        if re.search(pattern, normalized):
            found.append(skill)
    return found


def _estimate_experience_years(positions: list) -> float:
    """
    Rough estimate: sum of durations across all positions.
    Uses only positions with a start year; caps at 40 years.
    """
    if not positions:
        return 0.0

    import datetime
    current_year = datetime.date.today().year
    total = 0

    for pos in positions:
        start = pos.get("start_year")
        end   = pos.get("end_year") or current_year   # None = currently working
        if start and isinstance(start, int):
            duration = max(0, end - start)
            total += duration

    return min(float(total), 40.0)