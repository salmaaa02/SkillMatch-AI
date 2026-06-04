import { useEffect, useState } from "react";
import JobForm from "../components/JobForm";
import { listCandidates } from "../api/api";

export default function RecruiterPage({ latestJobId, onJobCreated }) {
  const [candidates, setCandidates] = useState([]);
  const [filterSkill, setFilterSkill] = useState("");

  useEffect(() => {
    listCandidates().then(setCandidates).catch(() => {});
  }, []);

  const filtered = candidates.filter((c) => {
    if (!filterSkill.trim()) return true;
    return (c.technical_skills || []).some((s) =>
      s.toLowerCase().includes(filterSkill.toLowerCase())
    );
  });

  return (
    <section className="panel">
      <header className="panel__header">
        <h2>Recruiter workspace</h2>
        <p className="muted">
          Create roles and review the talent pool.
        </p>
      </header>

      <JobForm onCreated={onJobCreated} />
      {latestJobId ? (
        <div className="summary-card">
          Latest job ID: <strong>{latestJobId}</strong>
        </div>
      ) : null}

      <hr style={{ margin: "24px 0", borderColor: "var(--border)" }} />

      <h3 style={{ marginBottom: 12 }}>Talent pool ({candidates.length} candidates)</h3>

      <label className="field" style={{ maxWidth: 300, marginBottom: 16 }}>
        Filter by skill
        <input
          type="text"
          value={filterSkill}
          onChange={(e) => setFilterSkill(e.target.value)}
          placeholder="e.g. python"
        />
      </label>

      {filtered.length === 0 ? (
        <p className="muted">No candidates found.</p>
      ) : (
        <div style={{ overflowX: "auto" }}>
          <table style={{ width: "100%", borderCollapse: "collapse", fontSize: 14 }}>
            <thead>
              <tr style={{ borderBottom: "2px solid var(--border)", textAlign: "left" }}>
                <th style={{ padding: "8px 12px" }}>ID</th>
                <th style={{ padding: "8px 12px" }}>Name</th>
                <th style={{ padding: "8px 12px" }}>Email</th>
                <th style={{ padding: "8px 12px" }}>Experience</th>
                <th style={{ padding: "8px 12px" }}>Skills</th>
                <th style={{ padding: "8px 12px" }}>Soft skill score</th>
              </tr>
            </thead>
            <tbody>
              {filtered.map((c) => (
                <tr key={c.id} style={{ borderBottom: "1px solid var(--border)" }}>
                  <td style={{ padding: "8px 12px" }}>{c.id}</td>
                  <td style={{ padding: "8px 12px" }}>{c.full_name}</td>
                  <td style={{ padding: "8px 12px", color: "var(--muted)" }}>{c.email}</td>
                  <td style={{ padding: "8px 12px" }}>{c.experience_years} yrs</td>
                  <td style={{ padding: "8px 12px" }}>
                    <div style={{ display: "flex", flexWrap: "wrap", gap: 4 }}>
                      {(c.technical_skills || []).filter(Boolean).map((s) => (
                        <span
                          key={s}
                          style={{
                            background: "var(--accent-muted, #e0f2fe)",
                            color: "var(--accent, #0369a1)",
                            borderRadius: 4,
                            padding: "2px 8px",
                            fontSize: 12,
                          }}
                        >
                          {s}
                        </span>
                      ))}
                    </div>
                  </td>
                  <td style={{ padding: "8px 12px" }}>{c.soft_skill_score?.toFixed(1)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </section>
  );
}
