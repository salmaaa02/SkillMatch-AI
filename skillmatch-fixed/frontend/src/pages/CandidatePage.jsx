import { useEffect, useState } from "react";
import CandidateForm from "../components/CandidateForm";
import LinkedInLogin from "../components/LinkedInLogin";

export default function CandidatePage({ latestCandidateId, onCandidateCreated }) {
  const [linkedInMsg, setLinkedInMsg] = useState("");

  // Handle LinkedIn OAuth redirect back to the app
  useEffect(() => {
    const params = new URLSearchParams(window.location.search);

    const candidateId = params.get("linkedin_candidate_id");
    const status      = params.get("linkedin_status");
    const error       = params.get("linkedin_error");

    if (candidateId) {
      onCandidateCreated(candidateId);
      const label = status === "merged" ? "merged with existing account" : "created";
      setLinkedInMsg(`✅ LinkedIn import successful — candidate #${candidateId} ${label}.`);
      // Clean URL without reload
      window.history.replaceState({}, "", window.location.pathname);
    } else if (error) {
      setLinkedInMsg(`❌ LinkedIn error: ${decodeURIComponent(error)}`);
      window.history.replaceState({}, "", window.location.pathname);
    }
  }, []);

  return (
    <section className="panel">
      <header className="panel__header">
        <h2>Candidate intake</h2>
        <p className="muted">
          Capture the candidate profile and CV to populate the talent database.
        </p>
      </header>

      <CandidateForm onCreated={onCandidateCreated} />

      <LinkedInLogin onImported={onCandidateCreated} />

      {linkedInMsg && (
        <div
          className={`summary-card ${linkedInMsg.startsWith("❌") ? "summary-card--error" : ""}`}
          style={{ marginTop: 12 }}
        >
          {linkedInMsg}
        </div>
      )}

      {latestCandidateId && !linkedInMsg && (
        <div className="summary-card">
          Latest candidate ID: <strong>{latestCandidateId}</strong>
        </div>
      )}
    </section>
  );
}
