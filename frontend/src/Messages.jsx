import { useState, useEffect, useRef } from "react";
import { API } from "./config";

function formatDate(isoStr) {
  const d = new Date(isoStr);
  const pad = (n) => String(n).padStart(2, "0");
  return (
    `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())} ` +
    `${pad(d.getHours())}:${pad(d.getMinutes())}`
  );
}

export default function Messages({ token, onUnauthorized }) {
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState("");
  const [sending, setSending] = useState(false);
  const [error, setError] = useState("");
  const bottomRef = useRef(null);

  async function fetchMessages() {
    try {
      const res = await fetch(`${API}/messages`, {
        headers: { Authorization: `Bearer ${token}` },
      });
      if (res.status === 401) { onUnauthorized(); return; }
      if (!res.ok) return;
      const data = await res.json();
      setMessages(data.messages || []);
    } catch (_) {}
  }

  useEffect(() => {
    fetchMessages();
    const id = setInterval(fetchMessages, 3000);
    return () => clearInterval(id);
  }, [token]);

  useEffect(() => {
    if (bottomRef.current) {
      bottomRef.current.scrollIntoView({ behavior: "smooth" });
    }
  }, [messages]);

  async function sendMessage() {
    const content = input.trim();
    if (!content) return;
    setSending(true);
    setError("");
    try {
      const res = await fetch(`${API}/messages`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify({ content }),
      });
      if (res.status === 401) { onUnauthorized(); return; }
      if (!res.ok) { setError("傳送失敗"); return; }
      setInput("");
      await fetchMessages();
    } catch (_) {
      setError("無法連線");
    } finally {
      setSending(false);
    }
  }

  async function deleteMessage(id) {
    if (!window.confirm("確定要刪除這則訊息嗎？")) return;
    try {
      const res = await fetch(`${API}/messages/${id}`, {
        method: "DELETE",
        headers: { Authorization: `Bearer ${token}` },
      });
      if (res.status === 401) { onUnauthorized(); return; }
      await fetchMessages();
    } catch (_) {
      setError("刪除失敗");
    }
  }

  function handleKeyDown(e) {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      sendMessage();
    }
  }

  return (
    <div style={styles.panel}>
      <h2 style={styles.panelTitle}>訊息</h2>
      <div style={styles.list}>
        {messages.length === 0 && (
          <p style={styles.empty}>尚無訊息</p>
        )}
        {messages.map((msg) => (
          <div key={msg.id} style={styles.item}>
            <div style={styles.itemContent}>{msg.content}</div>
            <div style={styles.itemMeta}>
              <span style={styles.time}>{formatDate(msg.created_at)}</span>
              <button
                style={styles.deleteBtn}
                onClick={() => deleteMessage(msg.id)}
                title="刪除"
              >
                刪除
              </button>
            </div>
          </div>
        ))}
        <div ref={bottomRef} />
      </div>
      {error && <p style={styles.error}>{error}</p>}
      <div style={styles.inputRow}>
        <textarea
          style={styles.textarea}
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={handleKeyDown}
          placeholder="輸入訊息，按 Enter 送出（Shift+Enter 換行）"
          rows={2}
          disabled={sending}
        />
        <button
          style={styles.sendBtn}
          onClick={sendMessage}
          disabled={sending || !input.trim()}
        >
          {sending ? "..." : "送出"}
        </button>
      </div>
    </div>
  );
}

const styles = {
  panel: {
    display: "flex",
    flexDirection: "column",
    height: "100%",
    backgroundColor: "#fff",
    borderRadius: "8px",
    boxShadow: "0 1px 6px rgba(0,0,0,0.08)",
    overflow: "hidden",
  },
  panelTitle: {
    margin: 0,
    padding: "1rem 1.25rem",
    borderBottom: "1px solid #e5e7eb",
    fontSize: "1.1rem",
    color: "#111",
    backgroundColor: "#f9fafb",
  },
  list: {
    flex: 1,
    overflowY: "auto",
    padding: "0.75rem 1rem",
    display: "flex",
    flexDirection: "column",
    gap: "0.5rem",
  },
  empty: {
    color: "#999",
    fontSize: "0.875rem",
    textAlign: "center",
    marginTop: "2rem",
  },
  item: {
    backgroundColor: "#f0f4ff",
    borderRadius: "6px",
    padding: "0.6rem 0.75rem",
  },
  itemContent: {
    whiteSpace: "pre-wrap",
    wordBreak: "break-word",
    fontSize: "0.95rem",
    color: "#1a1a1a",
  },
  itemMeta: {
    display: "flex",
    justifyContent: "space-between",
    alignItems: "center",
    marginTop: "0.35rem",
  },
  time: {
    fontSize: "0.75rem",
    color: "#888",
  },
  deleteBtn: {
    fontSize: "0.75rem",
    color: "#c0392b",
    background: "none",
    border: "none",
    cursor: "pointer",
    padding: "0 0.25rem",
  },
  error: {
    color: "#c0392b",
    fontSize: "0.8rem",
    margin: "0 1rem 0.25rem 1rem",
  },
  inputRow: {
    display: "flex",
    gap: "0.5rem",
    padding: "0.75rem 1rem",
    borderTop: "1px solid #e5e7eb",
    backgroundColor: "#f9fafb",
  },
  textarea: {
    flex: 1,
    padding: "0.5rem 0.75rem",
    border: "1px solid #ccc",
    borderRadius: "4px",
    fontSize: "0.9rem",
    resize: "none",
    fontFamily: "sans-serif",
    outline: "none",
  },
  sendBtn: {
    padding: "0.5rem 1rem",
    backgroundColor: "#2563eb",
    color: "#fff",
    border: "none",
    borderRadius: "4px",
    cursor: "pointer",
    fontWeight: "600",
    fontSize: "0.9rem",
    alignSelf: "flex-end",
  },
};
