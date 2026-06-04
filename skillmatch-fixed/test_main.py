"""
test_main.py
Backend integration tests – run from the project root:
  pytest test_main.py -v
"""

import pytest
import sys
import os

# Add Backend to path so imports work
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "Backend"))

from fastapi.testclient import TestClient
from main import app

client = TestClient(app)


def test_read_root():
    response = client.get("/")
    assert response.status_code == 200
    assert "SkillMatch AI" in response.json()["message"]


def test_health_check():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "healthy"}


def test_linkedin_auth_url_missing_credentials():
    response = client.get("/linkedin/auth-url")
    # Returns 500 when env vars not set, not a crash
    assert response.status_code in [200, 500]


def test_create_job():
    response = client.post("/jobs/create?title=ML+Engineer&required_skills=python%2Ctensorflow")
    assert response.status_code == 200
    data = response.json()
    assert data["title"] == "ML Engineer"
    assert "job_id" in data


def test_list_jobs():
    response = client.get("/jobs/")
    assert response.status_code == 200
    assert isinstance(response.json(), list)


def test_list_candidates():
    response = client.get("/candidates/")
    assert response.status_code == 200
    assert isinstance(response.json(), list)


def test_match_not_found():
    response = client.get("/jobs/match?candidate_id=9999&job_id=9999")
    assert response.status_code == 404


def test_full_flow():
    """Create a job, then try matching (no candidate yet → 404)."""
    # Create job
    r = client.post("/jobs/create?title=Backend+Dev&required_skills=python%2Cdocker%2Cgit")
    assert r.status_code == 200
    job_id = r.json()["job_id"]

    # Match with nonexistent candidate
    r2 = client.get(f"/jobs/match?candidate_id=9999&job_id={job_id}")
    assert r2.status_code == 404
