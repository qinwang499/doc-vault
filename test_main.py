"""第一个接口测试（2026-11-24）"""

from fastapi.testclient import TestClient

from main import app

client = TestClient(app)


def test_root_returns_ok():
    resp = client.get("/")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}


def test_unknown_path_returns_404():
    resp = client.get("/nonexistent")
    assert resp.status_code == 404

def test_get_doc_returns_id():
    resp = client.get("/documents/1")
    assert resp.status_code == 200
    assert resp.json() == {"id": 1}


def test_get_doc_rejects_non_int():
    resp = client.get("/documents/abc")
    assert resp.status_code == 422

def test_list_documents_uses_default_limit():
    resp = client.get("/documents")
    assert resp.status_code == 200
    assert len(resp.json()) == 3


def test_list_documents_respects_limit():
    resp = client.get("/documents?limit=1")
    assert resp.status_code == 200
    assert len(resp.json()) == 1


def test_list_documents_rejects_non_int_limit():
    resp = client.get("/documents?limit=abc")
    assert resp.status_code == 422

def test_create_doc_success():
    resp = client.post(
        "/documents",
        json={"title": "我的笔记", "url": "https://example.com"},
    )
    assert resp.status_code == 200
    assert resp.json() == {"title": "我的笔记", "url": "https://example.com"}


def test_create_doc_missing_title():
    resp = client.post("/documents", json={"url": "https://example.com"})
    assert resp.status_code == 422
    assert resp.json()["detail"][0]["type"] == "missing"
    assert resp.json()["detail"][0]["loc"] == ["body", "title"]