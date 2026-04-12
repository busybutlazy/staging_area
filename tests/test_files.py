"""Tests for /files endpoints."""

import io


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _upload_file(client, auth_headers, filename="test.txt", content=b"hello file"):
    """Upload a single file and return the full response."""
    return client.post(
        "/files",
        files={"file": (filename, io.BytesIO(content), "text/plain")},
        headers=auth_headers,
    )


# ---------------------------------------------------------------------------
# Unauthenticated access
# ---------------------------------------------------------------------------


class TestFilesUnauthenticated:
    def test_list_without_token_is_rejected(self, client):
        resp = client.get("/files")
        assert resp.status_code in (401, 403)

    def test_upload_without_token_is_rejected(self, client):
        resp = client.post(
            "/files",
            files={"file": ("x.txt", io.BytesIO(b"data"), "text/plain")},
        )
        assert resp.status_code in (401, 403)

    def test_download_without_token_is_rejected(self, client):
        resp = client.get("/files/1/download")
        assert resp.status_code in (401, 403)

    def test_delete_without_token_is_rejected(self, client):
        resp = client.delete("/files/1")
        assert resp.status_code in (401, 403)


# ---------------------------------------------------------------------------
# Authenticated: list files
# ---------------------------------------------------------------------------


class TestListFiles:
    def test_returns_200(self, client, auth_headers):
        resp = client.get("/files", headers=auth_headers)
        assert resp.status_code == 200

    def test_response_has_files_key(self, client, auth_headers):
        resp = client.get("/files", headers=auth_headers)
        assert "files" in resp.json()

    def test_empty_db_returns_empty_list(self, client, auth_headers):
        resp = client.get("/files", headers=auth_headers)
        assert resp.json()["files"] == []


# ---------------------------------------------------------------------------
# Authenticated: upload file
# ---------------------------------------------------------------------------


class TestUploadFile:
    def test_returns_201(self, client, auth_headers):
        resp = _upload_file(client, auth_headers)
        assert resp.status_code == 201

    def test_response_contains_expected_fields(self, client, auth_headers):
        resp = _upload_file(client, auth_headers, filename="hello.txt", content=b"hi")
        data = resp.json()
        assert "id" in data
        assert "filename" in data
        assert data["original_filename"] == "hello.txt"
        assert data["size_bytes"] == 2
        assert "mime_type" in data
        assert "created_at" in data

    def test_uploaded_file_appears_in_list(self, client, auth_headers):
        _upload_file(client, auth_headers, filename="appear.txt")
        resp = client.get("/files", headers=auth_headers)
        files = resp.json()["files"]
        assert len(files) == 1
        assert files[0]["original_filename"] == "appear.txt"

    def test_multiple_uploads_all_returned(self, client, auth_headers):
        for name in ("a.txt", "b.txt", "c.txt"):
            _upload_file(client, auth_headers, filename=name)
        resp = client.get("/files", headers=auth_headers)
        assert len(resp.json()["files"]) == 3

    def test_file_is_written_to_upload_dir(self, client, auth_headers, tmp_upload_dir):
        _upload_file(client, auth_headers, content=b"disk check")
        # At least one file should exist in the tmp upload directory
        stored = list(tmp_upload_dir.iterdir())
        assert len(stored) == 1
        assert stored[0].read_bytes() == b"disk check"


# ---------------------------------------------------------------------------
# Authenticated: download file
# ---------------------------------------------------------------------------


class TestDownloadFile:
    def test_download_returns_200(self, client, auth_headers):
        upload_resp = _upload_file(client, auth_headers, content=b"download me")
        file_id = upload_resp.json()["id"]
        resp = client.get(f"/files/{file_id}/download", headers=auth_headers)
        assert resp.status_code == 200

    def test_download_returns_correct_bytes(self, client, auth_headers):
        payload = b"exact bytes check"
        upload_resp = _upload_file(client, auth_headers, content=payload)
        file_id = upload_resp.json()["id"]
        resp = client.get(f"/files/{file_id}/download", headers=auth_headers)
        assert resp.content == payload

    def test_download_has_content_disposition_header(self, client, auth_headers):
        upload_resp = _upload_file(
            client, auth_headers, filename="myfile.txt", content=b"x"
        )
        file_id = upload_resp.json()["id"]
        resp = client.get(f"/files/{file_id}/download", headers=auth_headers)
        assert "content-disposition" in resp.headers
        assert "myfile.txt" in resp.headers["content-disposition"]

    def test_download_nonexistent_returns_404(self, client, auth_headers):
        resp = client.get("/files/99999/download", headers=auth_headers)
        assert resp.status_code == 404


# ---------------------------------------------------------------------------
# Authenticated: delete file
# ---------------------------------------------------------------------------


class TestDeleteFile:
    def test_delete_existing_returns_200(self, client, auth_headers):
        upload_resp = _upload_file(client, auth_headers)
        file_id = upload_resp.json()["id"]
        resp = client.delete(f"/files/{file_id}", headers=auth_headers)
        assert resp.status_code == 200

    def test_delete_response_contains_detail(self, client, auth_headers):
        upload_resp = _upload_file(client, auth_headers)
        file_id = upload_resp.json()["id"]
        resp = client.delete(f"/files/{file_id}", headers=auth_headers)
        assert "detail" in resp.json()

    def test_delete_removes_file_from_list(self, client, auth_headers):
        upload_resp = _upload_file(client, auth_headers)
        file_id = upload_resp.json()["id"]
        client.delete(f"/files/{file_id}", headers=auth_headers)
        resp = client.get("/files", headers=auth_headers)
        assert resp.json()["files"] == []

    def test_delete_removes_file_from_disk(self, client, auth_headers, tmp_upload_dir):
        _upload_file(client, auth_headers, content=b"will be gone")
        resp = client.get("/files", headers=auth_headers)
        file_id = resp.json()["files"][0]["id"]
        client.delete(f"/files/{file_id}", headers=auth_headers)
        assert list(tmp_upload_dir.iterdir()) == []

    def test_delete_nonexistent_returns_404(self, client, auth_headers):
        resp = client.delete("/files/99999", headers=auth_headers)
        assert resp.status_code == 404
