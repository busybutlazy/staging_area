import { useState, useEffect, useCallback, useRef } from "react";
import { getMessages, sendMessage, deleteMessage } from "../api.js";

const styles = {
  panel: {
    flex: 1,
    border: "1px solid #ddd",
    borderRadius: "6px",
    padding: "1rem",
    display: "flex",
    flexDirection: "column",
    minWidth: 0,
  },
  heading: {
    margin: "0 0 1rem 0",
    fontSize: "1.1rem",
  },
  list: {
    flex: 1,
    overflowY: "auto",
    marginBottom: "1rem",
    maxHeight: "400px",
  },
  item: {
    display: "flex",
    justifyContent: "space-between",
    alignItems: "flex-start",
    padding: "0.5rem 0",
    borderBottom: "1px solid #eee",
    gap: "0.5rem",
  },
  itemContent: {
    flex: 1,
    wordBreak: "break-word",
  },
  itemTime: {
    fontSize: "0.75rem",
    color: "#888",
    marginTop: "0.2rem",
  },
  deleteBtn: {
    background: "none",
    border: "1px solid #ccc",
    borderRadius: "4px",
    cursor: "pointer",
    padding: "0.15rem 0.4rem",
    fontSize: "0.75rem",
    color: "#c00",
    flexShrink: 0,
  },
  form: {
    display: "flex",
    gap: "0.5rem",
  },
  input: {
    flex: 1,
    padding: "0.4rem 0.6rem",
    border: "1px solid #ccc",
    borderRadius: "4px",
    fontSize: "0.95rem",
  },
  sendBtn: {
    padding: "0.4rem 0.9rem",
    backgroundColor: "#333",
    color: "#fff",
    border: "none",
    borderRadius: "4px",
    cursor: "pointer",
    fontSize: "0.95rem",
  },
  empty: {
    color: "#aaa",
    fontSize: "0.875rem",
  },
  error: {
    color: "#c00",
    fontSize: "0.8rem",
    marginBottom: "0.5rem",
  },
};

export default function MessagesPanel() {
  const [messages, setMessages] = useState([]);
  const [content, setContent] = useState("");
  const [sending, setSending] = useState(false);
  const [error, setError] = useState("");
  const intervalRef = useRef(null);

  const fetchMessages = useCallback(async () => {
    try {
      const data = await getMessages();
      setMessages(data);
    } catch {
      // 401 is handled globally; other errors silently ignored for polling
    }
  }, []);

  useEffect(() => {
    fetchMessages();
    intervalRef.current = setInterval(fetchMessages, 3000);
    return () => clearInterval(intervalRef.current);
  }, [fetchMessages]);

  async function handleSend(e) {
    e.preventDefault();
    const trimmed = content.trim();
    if (!trimmed) return;
    setSending(true);
    setError("");
    try {
      await sendMessage(trimmed);
      setContent("");
      await fetchMessages();
    } catch (err) {
      setError(err.message);
    } finally {
      setSending(false);
    }
  }

  async function handleDelete(id) {
    if (!confirm("確定要刪除這則訊息？")) return;
    try {
      await deleteMessage(id);
      await fetchMessages();
    } catch (err) {
      setError(err.message);
    }
  }

  return (
    <div style={styles.panel}>
      <h2 style={styles.heading}>訊息</h2>
      {error && <p style={styles.error}>{error}</p>}
      <div style={styles.list}>
        {messages.length === 0 ? (
          <p style={styles.empty}>目前沒有訊息</p>
        ) : (
          messages.map((msg) => (
            <div key={msg.id} style={styles.item}>
              <div style={styles.itemContent}>
                <div>{msg.content}</div>
                <div style={styles.itemTime}>
                  {new Date(msg.created_at).toLocaleString()}
                </div>
              </div>
              <button
                style={styles.deleteBtn}
                onClick={() => handleDelete(msg.id)}
              >
                刪除
              </button>
            </div>
          ))
        )}
      </div>
      <form style={styles.form} onSubmit={handleSend}>
        <input
          style={styles.input}
          type="text"
          placeholder="輸入訊息..."
          value={content}
          onChange={(e) => setContent(e.target.value)}
          disabled={sending}
        />
        <button style={styles.sendBtn} type="submit" disabled={sending}>
          {sending ? "送出中" : "送出"}
        </button>
      </form>
    </div>
  );
}
