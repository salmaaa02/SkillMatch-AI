export default function MatchResult({ result, loading, error }) {
  if (loading) {
    return <div className="result-card">Running the AI match…</div>;
  }

  if (error) {
    return <div className="result-card result-card--error">{error}</div>;
  }

  if (!result) {
    return (
      <div className="result-card result-card--empty">
        Run a match to view the AI scorecard.
      </div>
    );
  }

  const pct = (v) => ((v ?? 0) * 100).toFixed(1) + "%";

  return (
    <div className="result-grid">
      <div className="result-card">
        <h3>Score breakdown</h3>
        <dl>
          <div>
            <dt>Skill match ratio</dt>
            <dd>{pct(result.skill_match_ratio)}</dd>
          </div>
          <div>
            <dt>TF-IDF similarity</dt>
            <dd>{pct(result.tfidf_similarity)}</dd>
          </div>
          <div>
            <dt>BERT similarity</dt>
            <dd>{pct(result.bert_similarity)}</dd>
          </div>
          {result.ml_probability !== undefined && (
            <div>
              <dt>ML model probability</dt>
              <dd>{pct(result.ml_probability)}</dd>
            </div>
          )}
          <div>
            <dt>Hiring probability</dt>
            <dd className="accent">{pct(result.hiring_probability)}</dd>
          </div>
        </dl>
      </div>

      <div className="result-card">
        <h3>Missing skills</h3>
        {result.missing_skills && result.missing_skills.length > 0 ? (
          <ul>
            {result.missing_skills.map((skill) => (
              <li key={skill}>{skill}</li>
            ))}
          </ul>
        ) : (
          <p className="muted">All required skills are covered ✓</p>
        )}
      </div>

      <div className="result-card">
        <h3>Recommendations</h3>
        <ul>
          {(result.recommendations || []).map((item, i) => (
            <li key={i}>{item}</li>
          ))}
        </ul>
      </div>
    </div>
  );
}
