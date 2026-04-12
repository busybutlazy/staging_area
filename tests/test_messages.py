"""Tests for /messages endpoints."""


# ---------------------------------------------------------------------------
# Unauthenticated access
# ---------------------------------------------------------------------------


class TestMessagesUnauthenticated:
    def test_list_without_token_is_rejected(self, client):
        resp = client.get("/messages")
        assert resp.status_code in (401, 403)

    def test_create_without_token_is_rejected(self, client):
        resp = client.post("/messages", json={"content": "hello"})
        assert resp.status_code in (401, 403)

    def test_delete_without_token_is_rejected(self, client):
        resp = client.delete("/messages/1")
        assert resp.status_code in (401, 403)


# ---------------------------------------------------------------------------
# Authenticated: list messages
# ---------------------------------------------------------------------------


class TestListMessages:
    def test_returns_200(self, client, auth_headers):
        resp = client.get("/messages", headers=auth_headers)
        assert resp.status_code == 200

    def test_response_has_messages_key(self, client, auth_headers):
        resp = client.get("/messages", headers=auth_headers)
        data = resp.json()
        assert "messages" in data

    def test_empty_db_returns_empty_list(self, client, auth_headers):
        resp = client.get("/messages", headers=auth_headers)
        assert resp.json()["messages"] == []


# ---------------------------------------------------------------------------
# Authenticated: create message
# ---------------------------------------------------------------------------


class TestCreateMessage:
    def test_returns_201(self, client, auth_headers):
        resp = client.post(
            "/messages",
            json={"content": "hello world"},
            headers=auth_headers,
        )
        assert resp.status_code == 201

    def test_response_contains_expected_fields(self, client, auth_headers):
        resp = client.post(
            "/messages",
            json={"content": "hello world"},
            headers=auth_headers,
        )
        data = resp.json()
        assert "id" in data
        assert data["content"] == "hello world"
        assert "created_at" in data

    def test_created_message_appears_in_list(self, client, auth_headers):
        client.post(
            "/messages",
            json={"content": "persisted message"},
            headers=auth_headers,
        )
        resp = client.get("/messages", headers=auth_headers)
        messages = resp.json()["messages"]
        assert len(messages) == 1
        assert messages[0]["content"] == "persisted message"

    def test_multiple_messages_all_returned(self, client, auth_headers):
        for text in ("first", "second", "third"):
            client.post("/messages", json={"content": text}, headers=auth_headers)
        resp = client.get("/messages", headers=auth_headers)
        assert len(resp.json()["messages"]) == 3

    def test_empty_content_returns_400(self, client, auth_headers):
        resp = client.post(
            "/messages",
            json={"content": ""},
            headers=auth_headers,
        )
        assert resp.status_code == 400

    def test_whitespace_only_content_returns_400(self, client, auth_headers):
        resp = client.post(
            "/messages",
            json={"content": "   "},
            headers=auth_headers,
        )
        assert resp.status_code == 400

    def test_missing_content_field_returns_422(self, client, auth_headers):
        resp = client.post("/messages", json={}, headers=auth_headers)
        assert resp.status_code == 422


# ---------------------------------------------------------------------------
# Authenticated: delete message
# ---------------------------------------------------------------------------


class TestDeleteMessage:
    def _create_message(self, client, auth_headers, content="to delete"):
        resp = client.post(
            "/messages",
            json={"content": content},
            headers=auth_headers,
        )
        return resp.json()["id"]

    def test_delete_existing_returns_200(self, client, auth_headers):
        msg_id = self._create_message(client, auth_headers)
        resp = client.delete(f"/messages/{msg_id}", headers=auth_headers)
        assert resp.status_code == 200

    def test_delete_removes_message_from_list(self, client, auth_headers):
        msg_id = self._create_message(client, auth_headers)
        client.delete(f"/messages/{msg_id}", headers=auth_headers)
        resp = client.get("/messages", headers=auth_headers)
        assert resp.json()["messages"] == []

    def test_delete_nonexistent_returns_404(self, client, auth_headers):
        resp = client.delete("/messages/99999", headers=auth_headers)
        assert resp.status_code == 404

    def test_delete_response_contains_detail(self, client, auth_headers):
        msg_id = self._create_message(client, auth_headers)
        resp = client.delete(f"/messages/{msg_id}", headers=auth_headers)
        assert "detail" in resp.json()
