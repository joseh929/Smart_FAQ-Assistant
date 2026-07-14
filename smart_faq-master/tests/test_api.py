from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health_check():
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}


def test_get_categories():
    resp = client.get("/api/v1/categories")
    assert resp.status_code == 200
    cats = resp.json()
    assert isinstance(cats, list)
    assert len(cats) >= 5
    assert "admission" in cats


def test_submit_query():
    resp = client.post("/api/v1/query", json={"text": "What are the admission requirements?"})
    assert resp.status_code == 200
    data = resp.json()
    assert data["category"] == "admission"
    assert len(data["response"]) > 0
    assert 0 <= data["confidence"] <= 1


def test_submit_query_invalid():
    resp = client.post("/api/v1/query", json={"text": "xyzzy flurbo garblex"})
    assert resp.status_code == 404
