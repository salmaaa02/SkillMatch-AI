import { useState } from "react";
import { getLinkedInAuthUrl } from "../api/api";

export default function LinkedInLogin({ onImported }) {
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  async function handleLinkedInLogin() {
    setLoading(true);
    setError("");

    try {
      const data = await getLinkedInAuthUrl();
      if (!data.auth_url) throw new Error("Could not get LinkedIn auth URL.");
      window.location.href = data.auth_url;
    } catch (err) {
      setError(err.message || "LinkedIn login failed.");
      setLoading(false);
    }
  }

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: "8px", marginTop: "12px" }}>
      <div style={{ textAlign: "center", color: "var(--muted)", fontSize: "13px" }}>— or —</div>
      <button
        onClick={handleLinkedInLogin}
        disabled={loading}
        style={{
          display: "flex",
          alignItems: "center",
          justifyContent: "center",
          gap: "10px",
          padding: "10px 20px",
          background: "#0A66C2",
          color: "#fff",
          border: "none",
          borderRadius: "6px",
          cursor: loading ? "not-allowed" : "pointer",
          fontSize: "14px",
          fontWeight: 500,
          opacity: loading ? 0.7 : 1,
          width: "100%",
        }}
      >
        <svg width="18" height="18" viewBox="0 0 24 24" fill="white">
          <path d="M20.45 20.45h-3.55v-5.57c0-1.33-.03-3.04-1.85-3.04-1.86 0-2.14 1.45-2.14 2.95v5.66H9.36V9h3.41v1.56h.05c.47-.9 1.63-1.85 3.35-1.85 3.58 0 4.24 2.36 4.24 5.42v6.32zM5.34 7.43a2.06 2.06 0 1 1 0-4.12 2.06 2.06 0 0 1 0 4.12zM7.12 20.45H3.55V9h3.57v11.45zM22.22 0H1.77C.79 0 0 .77 0 1.72v20.56C0 23.23.79 24 1.77 24h20.45c.98 0 1.78-.77 1.78-1.72V1.72C24 .77 23.2 0 22.22 0z"/>
        </svg>
        {loading ? "Redirecting…" : "Import from LinkedIn"}
      </button>

      {error && (
        <span style={{ fontSize: "13px", color: "#dc2626" }}>{error}</span>
      )}

      <p style={{ fontSize: "12px", color: "var(--muted)", margin: 0, textAlign: "center" }}>
        We only read your profile and skills. We never post on your behalf.
      </p>
    </div>
  );
}
