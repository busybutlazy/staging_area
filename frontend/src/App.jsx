import { useState, useCallback } from "react";
import Login from "./Login";
import Messages from "./Messages";
import Files from "./Files";
import { API } from "./config";

function getToken() {
  return localStorage.getItem("staging_token") || null;
}

export default function App() {
  const [token, setToken] = useState(getToken);

  const handleLogin = useCallback((t) => {
    setToken(t);
  }, []);

  const handleUnauthorized = useCallback(() => {
    localStorage.removeItem("staging_token");
    setToken(null);
  }, []);

  async function handleLogout() {
    try {
      await fetch(`${API}/auth/logout`, {
        method: "POST",
        headers: { Authorization: `Bearer ${token}` },
      });
    } catch (_) {}
    localStorage.removeItem("staging_token");
    setToken(null);
  }

  if (!token) {
    return <Login onLogin={handleLogin} />;
  }

  return (
    <div style={styles.root}>
      <header style={styles.header}>
        <span style={styles.headerTitle}>STAGING_AREA</span>
        <button style={styles.logoutBtn} onClick={handleLogout}>
          登出
        </button>
      </header>
      <main style={styles.main}>
        <div style={styles.column}>
          <Messages token={token} onUnauthorized={handleUnauthorized} />
        </div>
        <div style={styles.column}>
          <Files token={token} onUnauthorized={handleUnauthorized} />
        </div>
      </main>
    </div>
  );
}

const styles = {
  root: {
    display: "flex",
    flexDirection: "column",
    height: "100vh",
    fontFamily: "sans-serif",
    backgroundColor: "#f0f2f5",
  },
  header: {
    display: "flex",
    alignItems: "center",
    justifyContent: "space-between",
    padding: "0.75rem 1.5rem",
    backgroundColor: "#1e3a5f",
    color: "#fff",
    boxShadow: "0 1px 4px rgba(0,0,0,0.2)",
    flexShrink: 0,
  },
  headerTitle: {
    fontSize: "1.1rem",
    fontWeight: "700",
    letterSpacing: "0.05em",
  },
  logoutBtn: {
    padding: "0.4rem 0.9rem",
    backgroundColor: "transparent",
    color: "#fff",
    border: "1px solid rgba(255,255,255,0.5)",
    borderRadius: "4px",
    cursor: "pointer",
    fontSize: "0.875rem",
  },
  main: {
    display: "flex",
    flex: 1,
    gap: "1rem",
    padding: "1rem",
    overflow: "hidden",
  },
  column: {
    flex: 1,
    minWidth: 0,
    overflow: "hidden",
    display: "flex",
    flexDirection: "column",
  },
};
