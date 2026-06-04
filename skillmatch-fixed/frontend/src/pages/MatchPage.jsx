import { useEffect, useState } from "react";
import { matchJob, listCandidates, listJobs } from "../api/api";
import MatchResult from "../components/MatchResult";

export default function MatchPage({ defaultCandidateId, defaultJobId }) {
  const [candidateId, setCandidateId] = useState(defaultCandidateId || "");
  const [jobId, setJobId] = useState(defaultJobId || "");
  const [candidates, setCandidates] = useState([]);
  const [jobs, setJobs] = useState([]);
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);
  const [error, setError] = useState("");

  // Load candidates and jobs for dropdowns
  useEffect(() => {
    listCandidates().then(setCandidates).catch(() => {});
    listJobs().then(setJobs).catch(() => {});
  }, []);

  useEffect(() => {
    if (defaultCandidateId) setCandidateId(String(defaultCandidateId));
  }, [defaultCandidateId]);

  useEffect(() => {
    if (defaultJobId) setJobId(String(defaultJobId));
  }, [defaultJobId]);

  async function handleSubmit(event) {
    event.preventDefault();
    setError("");
    setResult(null);

    try {
      setLoading(true);
      const response = await matchJob({
        candidateId: Number(candidateId),
        jobId: Number(jobId),
      });
      setResult(response);
    } catch (err) {
      setError(err.message || "Match request failed.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <section className="panel">
      <header className="panel__header">
        <h2>Match intelligence</h2>
        <p className="muted">
          Run the explainable AI scoring and review the candidate fit.
        </p>
      </header>
      <form className="form form--inline" onSubmit={handleSubmit}>
        <label className="field">
          Candidate
          {candidates.length > 0 ? (
            <select
              value={candidateId}
              onChange={(e) => setCandidateId(e.target.value)}
              required
            >
              <option value="">— select candidate —</option>
              {candidates.map((c) => (
                <option key={c.id} value={c.id}>
                  #{c.id} – {c.full_name}
                </option>
              ))}
            </select>
          ) : (
            <input
              type="number"
              value={candidateId}
              onChange={(e) => setCandidateId(e.target.value)}
              placeholder="Candidate ID"
              required
            />
          )}
        </label>
        <label className="field">
          Job
          {jobs.length > 0 ? (
            <select
              value={jobId}
              onChange={(e) => setJobId(e.target.value)}
              required
            >
              <option value="">— select job —</option>
              {jobs.map((j) => (
                <option key={j.id} value={j.id}>
                  #{j.id} – {j.title}
                </option>
              ))}
            </select>
          ) : (
            <input
              type="number"
              value={jobId}
              onChange={(e) => setJobId(e.target.value)}
              placeholder="Job ID"
              required
            />
          )}
        </label>
        <button className="btn btn--primary" type="submit" disabled={loading}>
          {loading ? "Matching…" : "Run match"}
        </button>
      </form>
      <MatchResult result={result} loading={loading} error={error} />
    </section>
  );
}
