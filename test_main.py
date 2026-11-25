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