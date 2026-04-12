import { useState, useEffect, useCallback, useRef } from "react";
import { getFiles, uploadFile, downloadFile, deleteFile } from "../api.js";

const MAX_SIZE_BYTES = 50 * 1024 * 1024; // 50MB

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
  itemInfo: {
    flex: 1,
    minWidth: 0,
  },
  filename: {
    wordBreak: "break-all",
    fontSize: "0.95rem",
  },
  meta: {
    fontSize: "0.75rem",
    color: "#888",
    marginTop: "0.2rem",
  },
  actions: {
    display: "flex",
    gap: "0.3rem",
    flexShrink: 0,
  },
  downloadBtn: {
    background: "none",
    border: "1px solid #ccc",
    borderRadius: "4px",
    cursor: "pointer",
    padding: "0.15rem 0.4rem",
    fontSize: "0.75rem",
    color: "#333",
  },
  deleteBtn: {
    background: "none",
    border: "1px solid #ccc",
    borderRadius: "4px",
    cursor: "pointer",
    padding: "0.15rem 0.4rem",
    fontSize: "0.75rem",
    color: "#c00",
  },
  uploadArea: {
    display: "flex",
    alignItems: "center",
    gap: "0.5rem",
  },
  fileInput: {
    flex: 1,
    fontSize: "0.875rem",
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
  uploadStatus: {
    fontSize: "0.8rem",
    color: "#555",
  },
};

function formatBytes(bytes) {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

export default function FilesPanel() {
  const [files, setFiles] = useState([]);
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState("");
  const fileInputRef = useRef(null);
  const intervalRef = useRef(null);

  const fetchFiles = useCallback(async () => {
    try {
      const data = await getFiles();
      setFiles(data);
    } catch {
      // 401 is handled globally; other errors silently ignored for polling
    }
  }, []);

  useEffect(() => {
    fetchFiles();
    intervalRef.current = setInterval(fetchFiles, 3000);
    return () => clearInterval(intervalRef.current);
  }, [fetchFiles]);

  async function handleUpload(e) {
    const file = e.target.files[0];
    if (!file) return;

    if (file.size > MAX_SIZE_BYTES) {
      setError("檔案超過 50MB 限制，請選擇較小的檔案");
      e.target.value = "";
      return;
    }

    setError("");
    setUploading(true);
    try {
      await uploadFile(file);
      await fetchFiles();
    } catch (err) {
      setError(err.message);
    } finally {
      setUploading(false);
      if (fileInputRef.current) fileInputRef.current.value = "";
    }
  }

  async function handleDownload(file) {
    try {
      await downloadFile(file.id, file.original_filename);
    } catch (err) {
      setError(err.message);
    }
  }

  async function handleDelete(id) {
    if (!confirm("確定要刪除這個檔案？")) return;
    try {
      await deleteFile(id);
      await fetchFiles();
    } catch (err) {
      setError(err.message);
    }
  }

  return (
    <div style={styles.panel}>
      <h2 style={styles.heading}>檔案</h2>
      {error && <p style={styles.error}>{error}</p>}
      <div style={styles.list}>
        {files.length === 0 ? (
          <p style={styles.empty}>目前沒有檔案</p>
        ) : (
          files.map((file) => (
            <div key={file.id} style={styles.item}>
              <div style={styles.itemInfo}>
                <div style={styles.filename}>{file.original_filename}</div>
                <div style={styles.meta}>
                  {formatBytes(file.size_bytes)} &middot; {file.mime_type} &middot;{" "}
                  {new Date(file.created_at).toLocaleString()}
                </div>
              </div>
              <div style={styles.actions}>
                <button
                  style={styles.downloadBtn}
                  onClick={() => handleDownload(file)}
                >
                  下載
                </button>
                <button
                  style={styles.deleteBtn}
                  onClick={() => handleDelete(file.id)}
                >
                  刪除
                </button>
              </div>
            </div>
          ))
        )}
      </div>
      <div style={styles.uploadArea}>
        <input
          ref={fileInputRef}
          style={styles.fileInput}
          type="file"
          onChange={handleUpload}
          disabled={uploading}
        />
        {uploading && <span style={styles.uploadStatus}>上傳中...</span>}
      </div>
    </div>
  );
}
