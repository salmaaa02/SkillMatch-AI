import pytest
from fastapi.testclient import TestClient

import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "Backend"))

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
    # Should return 500 if env vars not set, not crash
    assert response.status_code in [200, 500]

def test_create_job():
    response = client.post("/jobs/create?title=ML+Engineer&required_skills=python,tensorflow")
    assert response.status_code == 200
    assert response.json()["title"] == "ML Engineer"

def test_match_not_found():
    response = client.get("/jobs/match?candidate_id=9999&job_id=9999")
    assert response.status_code == 404
