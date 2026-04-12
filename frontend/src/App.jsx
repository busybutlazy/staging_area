import { useState, useEffect } from "react";
import LoginForm from "./components/LoginForm.jsx";
import MessagesPanel from "./components/MessagesPanel.jsx";
import FilesPanel from "./components/FilesPanel.jsx";

const styles = {
  app: {
    fontFamily: "sans-serif",
    minHeight: "100vh",
    backgroundColor: "#f5f5f5",
  },
  navbar: {
    display: "flex",
    justifyContent: "space-between",
    alignItems: "center",
    padding: "0.75rem 1.5rem",
    backgroundColor: "#333",
    color: "#fff",
  },
  navTitle: {
    margin: 0,
    fontSize: "1.2rem",
    fontWeight: "bold",
    letterSpacing: "0.05em",
  },
  logoutBtn: {
    background: "none",
    border: "1px solid #aaa",
    borderRadius: "4px",
    color: "#fff",
    cursor: "pointer",
    padding: "0.3rem 0.75rem",
    fontSize: "0.875rem",
  },
  main: {
    display: "flex",
    gap: "1rem",
    padding: "1.5rem",
    maxWidth: "1100px",
    margin: "0 auto",
  },
};

export default function App() {
  const [isLoggedIn, setIsLoggedIn] = useState(
    () => !!localStorage.getItem("access_token")
  );

  useEffect(() => {
    function handleUnauthorized() {
      setIsLoggedIn(false);
    }
    window.addEventListener("unauthorized", handleUnauthorized);
    return () => window.removeEventListener("unauthorized", handleUnauthorized);
  }, []);

  function handleLoginSuccess() {
    setIsLoggedIn(true);
  }

  function handleLogout() {
    localStorage.removeItem("access_token");
    setIsLoggedIn(false);
  }

  if (!isLoggedIn) {
    return <LoginForm onLoginSuccess={handleLoginSuccess} />;
  }

  return (
    <div style={styles.app}>
      <nav style={styles.navbar}>
        <h1 style={styles.navTitle}>STAGING_AREA</h1>
        <button style={styles.logoutBtn} onClick={handleLogout}>
          登出
        </button>
      </nav>
      <main style={styles.main}>
        <MessagesPanel />
        <FilesPanel />
      </main>
    </div>
  );
}
