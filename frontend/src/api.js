const BASE_URL = `http://${window.location.hostname}:8000`;

function getToken() {
  return localStorage.getItem("access_token");
}

function authHeaders() {
  return {
    Authorization: `Bearer ${getToken()}`,
  };
}

async function handleResponse(res) {
  if (res.status === 401) {
    localStorage.removeItem("access_token");
    window.dispatchEvent(new Event("unauthorized"));
    throw new Error("Unauthorized");
  }
  if (!res.ok) {
    const text = await res.text();
    throw new Error(text || `HTTP ${res.status}`);
  }
  return res;
}

export async function login(username, password) {
  const res = await fetch(`${BASE_URL}/auth/login`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ username, password }),
  });
  if (!res.ok) {
    throw new Error("登入失敗，請確認帳號密碼");
  }
  const data = await res.json();
  return data;
}

export async function getMessages() {
  const res = await fetch(`${BASE_URL}/messages`, {
    headers: authHeaders(),
  });
  await handleResponse(res);
  const data = await res.json();
  return data.messages ?? [];
}

export async function sendMessage(content) {
  const res = await fetch(`${BASE_URL}/messages`, {
    method: "POST",
    headers: { ...authHeaders(), "Content-Type": "application/json" },
    body: JSON.stringify({ content }),
  });
  await handleResponse(res);
  return res.json();
}

export async function deleteMessage(id) {
  const res = await fetch(`${BASE_URL}/messages/${id}`, {
    method: "DELETE",
    headers: authHeaders(),
  });
  await handleResponse(res);
}

export async function getFiles() {
  const res = await fetch(`${BASE_URL}/files`, {
    headers: authHeaders(),
  });
  await handleResponse(res);
  const data = await res.json();
  return data.files ?? [];
}

export async function uploadFile(file) {
  const formData = new FormData();
  formData.append("file", file);
  const res = await fetch(`${BASE_URL}/files`, {
    method: "POST",
    headers: authHeaders(),
    body: formData,
  });
  await handleResponse(res);
  return res.json();
}

export async function downloadFile(id, filename) {
  const res = await fetch(`${BASE_URL}/files/${id}/download`, {
    headers: authHeaders(),
  });
  await handleResponse(res);
  const blob = await res.blob();
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  document.body.removeChild(a);
  URL.revokeObjectURL(url);
}

export async function deleteFile(id) {
  const res = await fetch(`${BASE_URL}/files/${id}`, {
    method: "DELETE",
    headers: authHeaders(),
  });
  await handleResponse(res);
}
