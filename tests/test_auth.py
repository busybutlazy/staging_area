"""Tests for POST /auth/login endpoint."""


class TestLoginSuccess:
    def test_returns_200(self, client):
        resp = client.post(
            "/auth/login",
            json={"username": "testuser", "password": "testpass"},
        )
        assert resp.status_code == 200

    def test_response_contains_access_token(self, client):
        resp = client.post(
            "/auth/login",
            json={"username": "testuser", "password": "testpass"},
        )
        data = resp.json()
        assert "access_token" in data
        assert isinstance(data["access_token"], str)
        assert len(data["access_token"]) > 0

    def test_response_token_type_is_bearer(self, client):
        resp = client.post(
            "/auth/login",
            json={"username": "testuser", "password": "testpass"},
        )
        assert resp.json()["token_type"] == "bearer"

    def test_response_contains_expires_in(self, client):
        resp = client.post(
            "/auth/login",
            json={"username": "testuser", "password": "testpass"},
        )
        data = resp.json()
        assert "expires_in" in data
        assert isinstance(data["expires_in"], int)
        assert data["expires_in"] > 0


class TestLoginFailure:
    def test_wrong_password_returns_401(self, client):
        resp = client.post(
            "/auth/login",
            json={"username": "testuser", "password": "wrongpassword"},
        )
        assert resp.status_code == 401

    def test_wrong_username_returns_401(self, client):
        resp = client.post(
            "/auth/login",
            json={"username": "nobody", "password": "testpass"},
        )
        assert resp.status_code == 401

    def test_both_wrong_returns_401(self, client):
        resp = client.post(
            "/auth/login",
            json={"username": "bad", "password": "bad"},
        )
        assert resp.status_code == 401

    def test_missing_password_field_returns_422(self, client):
        resp = client.post(
            "/auth/login",
            json={"username": "testuser"},
        )
        assert resp.status_code == 422

    def test_missing_username_field_returns_422(self, client):
        resp = client.post(
            "/auth/login",
            json={"password": "testpass"},
        )
        assert resp.status_code == 422

    def test_empty_body_returns_422(self, client):
        resp = client.post("/auth/login", json={})
        assert resp.status_code == 422
