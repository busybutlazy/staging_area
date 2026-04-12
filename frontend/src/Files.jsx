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

function formatSize(bytes) {
  if (bytes >= 1024 * 1024) {
    return (bytes / (1024 * 1024)).toFixed(1) + " MB";
  }
  return (bytes / 1024).toFixed(1) + " KB";
}

export default function Files({ token, onUnauthorized }) {
  const [files, setFiles] = useState([]);
  const [selectedFile, setSelectedFile] = useState(null);
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState("");
  const [downloadingId, setDownloadingId] = useState(null);
  const fileInputRef = useRef(null);

  async function fetchFiles() {
    try {
      const res = await fetch(`${API}/files`, {
        headers: { Authorization: `Bearer ${token}` },
      });
      if (res.status === 401) { onUnauthorized(); return; }
      if (!res.ok) return;
      const data = await res.json();
      const sorted = (data.files || []).sort(
        (a, b) => new Date(b.created_at) - new Date(a.created_at)
      );
      setFiles(sorted);
    } catch (_) {}
  }

  useEffect(() => {
    fetchFiles();
  }, [token]);

  async function handleUpload() {
    if (!selectedFile) return;
    setUploading(true);
    setError("");
    try {
      const form = new FormData();
      form.append("file", selectedFile);
      const res = await fetch(`${API}/files/upload`, {
        method: "POST",
        headers: { Authorization: `Bearer ${token}` },
        body: form,
      });
      if (res.status === 401) { onUnauthorized(); return; }
      if (!res.ok) { setError("上傳失敗"); return; }
      setSelectedFile(null);
      if (fileInputRef.current) fileInputRef.current.value = "";
      await fetchFiles();
    } catch (_) {
      setError("無法連線");
    } finally {
      setUploading(false);
    }
  }

  async function handleDownload(file) {
    setDownloadingId(file.id);
    setError("");
    try {
      const res = await fetch(`${API}/files/${file.id}/download`, {
        headers: { Authorization: `Bearer ${token}` },
      });
      if (res.status === 401) { onUnauthorized(); return; }
      if (!res.ok) { setError("下載失敗"); return; }
      const blob = await res.blob();
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = file.original_filename;
      document.body.appendChild(a);
      a.click();
      a.remove();
      URL.revokeObjectURL(url);
    } catch (_) {
      setError("下載失敗");
    } finally {
      setDownloadingId(null);
    }
  }

  async function handleDelete(id) {
    if (!window.confirm("確定要刪除這個檔案嗎？")) return;
    try {
      const res = await fetch(`${API}/files/${id}`, {
        method: "DELETE",
        headers: { Authorization: `Bearer ${token}` },
      });
      if (res.status === 401) { onUnauthorized(); return; }
      await fetchFiles();
    } catch (_) {
      setError("刪除失敗");
    }
  }

  return (
    <div style={styles.panel}>
      <h2 style={styles.panelTitle}>檔案</h2>
      <div style={styles.uploadRow}>
        <input
          ref={fileInputRef}
          type="file"
          style={{ display: "none" }}
          onChange={(e) => setSelectedFile(e.target.files[0] || null)}
        />
        <button
          style={styles.chooseBtn}
          onClick={() => fileInputRef.current && fileInputRef.current.click()}
          disabled={uploading}
        >
          選擇檔案
        </button>
        <span style={styles.filename}>
          {selectedFile ? selectedFile.name : "未選擇檔案"}
        </span>
        <button
          style={{
            ...styles.uploadBtn,
            opacity: !selectedFile || uploading ? 0.5 : 1,
          }}
          onClick={handleUpload}
          disabled={!selectedFile || uploading}
        >
          {uploading ? "上傳中..." : "上傳"}
        </button>
      </div>
      {error && <p style={styles.error}>{error}</p>}
      <div style={styles.list}>
        {files.length === 0 && (
          <p style={styles.empty}>尚無檔案</p>
        )}
        {files.map((file) => (
          <div key={file.id} style={styles.item}>
            <div style={styles.fileInfo}>
              <span style={styles.fileName}>{file.original_filename}</span>
              <span style={styles.fileMeta}>
                {formatSize(file.size_bytes)} &nbsp;|&nbsp; {formatDate(file.created_at)}
              </span>
            </div>
            <div style={styles.actions}>
              <button
                style={styles.downloadBtn}
                onClick={() => handleDownload(file)}
                disabled={downloadingId === file.id}
              >
                {downloadingId === file.id ? "下載中..." : "下載"}
              </button>
              <button
                style={styles.deleteBtn}
                onClick={() => handleDelete(file.id)}
              >
                刪除
              </button>
            </div>
          </div>
        ))}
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
  uploadRow: {
    display: "flex",
    alignItems: "center",
    gap: "0.5rem",
    padding: "0.75rem 1rem",
    borderBottom: "1px solid #e5e7eb",
    backgroundColor: "#f9fafb",
    flexWrap: "wrap",
  },
  chooseBtn: {
    padding: "0.45rem 0.9rem",
    backgroundColor: "#6b7280",
    color: "#fff",
    border: "none",
    borderRadius: "4px",
    cursor: "pointer",
    fontSize: "0.85rem",
    fontWeight: "600",
    whiteSpace: "nowrap",
  },
  filename: {
    flex: 1,
    fontSize: "0.85rem",
    color: "#555",
    overflow: "hidden",
    textOverflow: "ellipsis",
    whiteSpace: "nowrap",
    minWidth: 0,
  },
  uploadBtn: {
    padding: "0.45rem 0.9rem",
    backgroundColor: "#16a34a",
    color: "#fff",
    border: "none",
    borderRadius: "4px",
    cursor: "pointer",
    fontSize: "0.85rem",
    fontWeight: "600",
    whiteSpace: "nowrap",
  },
  error: {
    color: "#c0392b",
    fontSize: "0.8rem",
    margin: "0 1rem 0.25rem 1rem",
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
    display: "flex",
    alignItems: "center",
    justifyContent: "space-between",
    backgroundColor: "#f0fdf4",
    borderRadius: "6px",
    padding: "0.6rem 0.75rem",
    gap: "0.5rem",
  },
  fileInfo: {
    display: "flex",
    flexDirection: "column",
    flex: 1,
    minWidth: 0,
    overflow: "hidden",
  },
  fileName: {
    fontSize: "0.9rem",
    color: "#1a1a1a",
    fontWeight: "500",
    overflow: "hidden",
    textOverflow: "ellipsis",
    whiteSpace: "nowrap",
  },
  fileMeta: {
    fontSize: "0.75rem",
    color: "#888",
    marginTop: "0.2rem",
  },
  actions: {
    display: "flex",
    gap: "0.4rem",
    flexShrink: 0,
  },
  downloadBtn: {
    padding: "0.35rem 0.7rem",
    backgroundColor: "#2563eb",
    color: "#fff",
    border: "none",
    borderRadius: "4px",
    cursor: "pointer",
    fontSize: "0.8rem",
    fontWeight: "600",
  },
  deleteBtn: {
    padding: "0.35rem 0.7rem",
    backgroundColor: "none",
    color: "#c0392b",
    border: "1px solid #c0392b",
    borderRadius: "4px",
    cursor: "pointer",
    fontSize: "0.8rem",
    background: "none",
  },
};
