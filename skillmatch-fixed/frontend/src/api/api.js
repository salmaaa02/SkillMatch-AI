/**
 * api.js
 * -------
 * All HTTP calls to the FastAPI backend.
 *
 * In Docker (production): requests go to /api/* which nginx proxies to backend:8000
 * In local dev (npm run dev): requests go directly to http://localhost:8000
 *   because vite.config.js has a proxy rule for /api -> http://localhost:8000
 */
const API_URL = "/api";

export const API_BASE = API_URL;

async function handleResponse(res) {
  const text = await res.text();
  let data = {};

  if (text) {
    try {
      data = JSON.parse(text);
    } catch {
      data = { error: text };
    }
  }

  if (!res.ok) {
    throw new Error(data.detail || data.error || res.statusText);
  }

  return data;
}

export async function uploadCandidateCv({ fullName, email, experienceYears, file }) {
  const formData = new FormData();
  formData.append("full_name", fullName);
  formData.append("email", email);
  formData.append("experience_years", String(experienceYears));
  formData.append("file", file);

  const res = await fetch(`${API_URL}/candidates/upload-cv`, {
    method: "POST",
    body: formData,
  });

  return handleResponse(res);
}

export async function createJob({ title, requiredSkills }) {
  const url = new URL(`${API_URL}/jobs/create`, window.location.origin);
  url.searchParams.set("title", title);
  url.searchParams.set("required_skills", requiredSkills);

  const res = await fetch(url, { method: "POST" });
  return handleResponse(res);
}

export async function listCandidates() {
  const res = await fetch(`${API_URL}/candidates/`);
  return handleResponse(res);
}

export async function listJobs() {
  const res = await fetch(`${API_URL}/jobs/`);
  return handleResponse(res);
}

export async function matchJob({ candidateId, jobId }) {
  const url = new URL(`${API_URL}/jobs/match`, window.location.origin);
  url.searchParams.set("candidate_id", String(candidateId));
  url.searchParams.set("job_id", String(jobId));

  const res = await fetch(url, { method: "GET" });
  return handleResponse(res);
}

export async function getLinkedInAuthUrl() {
  const res = await fetch(`${API_URL}/linkedin/auth-url`);
  return handleResponse(res);
}
