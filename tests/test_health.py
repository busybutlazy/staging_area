"""Tests for GET /health endpoint."""


def test_health_returns_200(client):
    resp = client.get("/health")
    assert resp.status_code == 200


def test_health_response_body(client):
    resp = client.get("/health")
    data = resp.json()
    assert data == {"status": "ok", "service": "backend"}
