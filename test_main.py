"""doc-vault 接口测试"""

from datetime import datetime, timedelta, timezone

import jwt
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from db import Base, User, get_db
from main import app
from security import ALGORITHM, SECRET_KEY, create_access_token


client = TestClient(app)

U1 = "https://a.com/1"
U2 = "https://b.com/2"

test_engine = create_engine(
    "sqlite://",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)


def override_get_db():
    with Session(test_engine) as session:
        yield session


app.dependency_overrides[get_db] = override_get_db


@pytest.fixture(autouse=True)
def fresh_db():
    """每个测试前重建表，并准备一个真实存在的测试用户。"""
    Base.metadata.drop_all(test_engine)
    Base.metadata.create_all(test_engine)

    # 直接插一行用户（不走 /register，省掉 bcrypt 的耗时）
    with Session(test_engine) as s:
        s.add(User(username="testuser", password_hash="x"))
        s.commit()

    client.headers["Authorization"] = f"Bearer {create_access_token('testuser')}"
    yield


def test_root_returns_ok():
    resp = client.get("/")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"


def test_ui_page_is_served():
    resp = client.get("/ui/")
    assert resp.status_code == 200
    assert "text/html" in resp.headers["content-type"]
    assert "doc-vault" in resp.text


def test_unknown_path_returns_404():
    resp = client.get("/nonexistent")
    assert resp.status_code == 404


def test_create_doc_success():
    resp = client.post(
        "/documents",
        json={"title": "我的笔记", "url": "https://example.com/a"},
    )
    assert resp.status_code == 201
    assert resp.json() == {
        "id": 1,
        "title": "我的笔记",
        "url": "https://example.com/a",
    }


def test_create_doc_missing_title():
    resp = client.post("/documents", json={"url": U1})
    assert resp.status_code == 422
    assert resp.json()["detail"][0]["type"] == "missing"


def test_create_doc_empty_title():
    resp = client.post("/documents", json={"title": "", "url": U1})
    assert resp.status_code == 422
    assert resp.json()["detail"][0]["type"] == "string_too_short"


def test_create_doc_title_too_long():
    resp = client.post("/documents", json={"title": "x" * 101, "url": U1})
    assert resp.status_code == 422
    assert resp.json()["detail"][0]["type"] == "string_too_long"


def test_create_doc_title_100_ok():
    resp = client.post("/documents", json={"title": "x" * 100, "url": U1})
    assert resp.status_code == 201


def test_create_doc_rejects_bad_url():
    resp = client.post("/documents", json={"title": "标题", "url": "abc"})
    assert resp.status_code == 422
    assert resp.json()["detail"][0]["type"] == "url_parsing"


def test_create_doc_rejects_ftp_url():
    resp = client.post("/documents", json={"title": "标题", "url": "ftp://a.com/x"})
    assert resp.status_code == 422
    assert resp.json()["detail"][0]["type"] == "url_scheme"


def test_create_doc_adds_trailing_slash():
    resp = client.post("/documents", json={"title": "标题", "url": "https://a.com"})
    assert resp.status_code == 201
    assert resp.json()["url"] == "https://a.com/"


def test_create_two_docs_get_increasing_ids():
    a = client.post("/documents", json={"title": "a", "url": U1}).json()
    b = client.post("/documents", json={"title": "b", "url": U2}).json()
    assert a["id"] == 1
    assert b["id"] == 2


def test_list_empty_at_start():
    resp = client.get("/documents")
    assert resp.status_code == 200
    assert resp.json() == []


def test_list_returns_created_docs():
    client.post("/documents", json={"title": "a", "url": U1})
    client.post("/documents", json={"title": "b", "url": U2})
    resp = client.get("/documents")
    assert len(resp.json()) == 2


def test_list_uses_default_limit():
    for i in range(5):
        client.post("/documents", json={"title": f"t{i}", "url": U1})
    resp = client.get("/documents")
    assert len(resp.json()) == 3


def test_list_respects_limit():
    for i in range(5):
        client.post("/documents", json={"title": f"t{i}", "url": U1})
    resp = client.get("/documents?limit=2")
    assert len(resp.json()) == 2


def test_list_rejects_non_int_limit():
    resp = client.get("/documents?limit=abc")
    assert resp.status_code == 422


def test_list_rejects_limit_over_100():
    resp = client.get("/documents?limit=101")
    assert resp.status_code == 422
    assert resp.json()["detail"][0]["type"] == "less_than_equal"


def test_list_limit_100_ok():
    resp = client.get("/documents?limit=100")
    assert resp.status_code == 200


def test_list_rejects_zero_limit():
    resp = client.get("/documents?limit=0")
    assert resp.status_code == 422
    assert resp.json()["detail"][0]["type"] == "greater_than_equal"


def test_get_doc_found():
    client.post("/documents", json={"title": "a", "url": U1})
    resp = client.get("/documents/1")
    assert resp.status_code == 200
    assert resp.json()["title"] == "a"


def test_get_doc_not_found():
    resp = client.get("/documents/999")
    assert resp.status_code == 404
    assert resp.json() == {"detail": "没有这一篇"}


def test_get_doc_rejects_non_int():
    resp = client.get("/documents/abc")
    assert resp.status_code == 422


def test_get_doc_rejects_zero_id():
    resp = client.get("/documents/0")
    assert resp.status_code == 422
    assert resp.json()["detail"][0]["type"] == "greater_than_equal"


def test_delete_doc_success():
    client.post("/documents", json={"title": "a", "url": U1})
    resp = client.delete("/documents/1")
    assert resp.status_code == 200
    assert resp.json() == {"deleted": 1}
    assert client.get("/documents").json() == []


def test_delete_doc_not_found():
    resp = client.delete("/documents/999")
    assert resp.status_code == 404


def test_delete_doc_rejects_zero_id():
    resp = client.delete("/documents/0")
    assert resp.status_code == 422


def test_update_title_only():
    client.post("/documents", json={"title": "旧", "url": U1})
    resp = client.patch("/documents/1", json={"title": "新"})
    assert resp.status_code == 200
    assert resp.json() == {"id": 1, "title": "新", "url": U1}


def test_update_url_only():
    client.post("/documents", json={"title": "t", "url": U1})
    resp = client.patch("/documents/1", json={"url": "https://new.com/y"})
    assert resp.json() == {"id": 1, "title": "t", "url": "https://new.com/y"}


def test_update_not_found():
    resp = client.patch("/documents/999", json={"title": "x"})
    assert resp.status_code == 404


def test_create_doc_hides_internal_note():
    resp = client.post("/documents", json={"title": "t", "url": U1})
    assert resp.status_code == 201
    assert "internal_note" not in resp.json()


def test_list_hides_internal_note():
    client.post("/documents", json={"title": "t", "url": U1})
    resp = client.get("/documents")
    assert "internal_note" not in resp.json()[0]


def test_get_doc_hides_internal_note():
    client.post("/documents", json={"title": "t", "url": U1})
    resp = client.get("/documents/1")
    assert "internal_note" not in resp.json()


def test_problems_missing_title_chinese():
    resp = client.post("/documents", json={"url": U1})
    assert resp.status_code == 422
    assert resp.json()["problems"][0] == {"field": "标题", "reason": "缺少必填项"}


def test_problems_bad_url_chinese():
    resp = client.post("/documents", json={"title": "t", "url": "abc"})
    assert resp.json()["problems"][0]["reason"] == "不是合法的网址"


def test_problems_keeps_raw_detail():
    resp = client.post("/documents", json={"title": "", "url": U1})
    assert resp.json()["detail"][0]["type"] == "string_too_short"


def test_problems_broken_json():
    resp = client.post(
        "/documents",
        content='{"title": "x",}',
        headers={"Content-Type": "application/json"},
    )
    assert resp.status_code == 422
    assert resp.json()["problems"][0] == {"field": "请求体", "reason": "JSON 格式不正确"}


def test_register_success():
    resp = client.post("/register", json={"username": "xiaokuang", "password": "mypass123"})
    assert resp.status_code == 201
    body = resp.json()
    assert body["username"] == "xiaokuang"
    assert isinstance(body["id"], int)


def test_register_hides_password_hash():
    resp = client.post("/register", json={"username": "xiaokuang", "password": "mypass123"})
    assert "password_hash" not in resp.json()
    assert "password" not in resp.json()


def test_register_duplicate_username():
    client.post("/register", json={"username": "xiaokuang", "password": "mypass123"})
    resp = client.post("/register", json={"username": "xiaokuang", "password": "other123"})
    assert resp.status_code == 400
    assert resp.json()["detail"] == "用户名已被占用"


def test_register_short_password():
    resp = client.post("/register", json={"username": "someone", "password": "123"})
    assert resp.status_code == 422
    assert resp.json()["detail"][0]["type"] == "string_too_short"


def test_register_stores_hash_not_plaintext():
    client.post("/register", json={"username": "xiaokuang", "password": "mypass123"})
    with Session(test_engine) as s:
        u = s.scalars(select(User).where(User.username == "xiaokuang")).first()
    assert u is not None
    assert u.password_hash != "mypass123"
    assert u.password_hash.startswith("$2b$")


def test_login_success():
    client.post("/register", json={"username": "xiaokuang", "password": "mypass123"})
    resp = client.post("/login", json={"username": "xiaokuang", "password": "mypass123"})
    assert resp.status_code == 200
    assert "access_token" in resp.json()
    assert resp.json()["token_type"] == "bearer"


def test_login_wrong_password():
    client.post("/register", json={"username": "xiaokuang", "password": "mypass123"})
    resp = client.post("/login", json={"username": "xiaokuang", "password": "wrongpass"})
    assert resp.status_code == 401
    assert resp.json()["detail"] == "用户名或密码不正确"


def test_login_unknown_user_same_message():
    resp = client.post("/login", json={"username": "nobody", "password": "mypass123"})
    assert resp.status_code == 401
    assert resp.json()["detail"] == "用户名或密码不正确"


anon_client = TestClient(app)


def test_documents_require_token():
    resp = anon_client.get("/documents")
    assert resp.status_code == 401
    assert resp.json()["detail"] == "请先登录"


def test_documents_reject_bad_token():
    resp = anon_client.get("/documents", headers={"Authorization": "Bearer garbage"})
    assert resp.status_code == 401
    assert resp.json()["detail"] == "登录已过期，请重新登录"


def test_create_doc_requires_token():
    resp = anon_client.post("/documents", json={"title": "t", "url": U1})
    assert resp.status_code == 401


@pytest.mark.parametrize(
    "method,path,body",
    [
        ("GET", "/documents", None),
        ("GET", "/documents/1", None),
        ("POST", "/documents", {"title": "t", "url": U1}),
        ("PATCH", "/documents/1", {"title": "t"}),
        ("DELETE", "/documents/1", None),
    ],
)
def test_every_doc_endpoint_needs_token(method, path, body):
    """五个文档接口，一个都不能漏。"""
    resp = anon_client.request(method, path, json=body)
    assert resp.status_code == 401
    assert resp.json()["detail"] == "请先登录"


def test_expired_token_rejected():
    expired = jwt.encode(
        {"sub": "testuser", "exp": datetime.now(timezone.utc) - timedelta(minutes=1)},
        SECRET_KEY,
        algorithm=ALGORITHM,
    )
    resp = anon_client.get(
        "/documents",
        headers={"Authorization": f"Bearer {expired}"},
    )
    assert resp.status_code == 401
    assert resp.json()["detail"] == "登录已过期，请重新登录"


def test_register_and_login_do_not_need_token():
    reg = anon_client.post(
        "/register",
        json={"username": "anonuser", "password": "mypass123"},
    )
    assert reg.status_code == 201
    login = anon_client.post(
        "/login",
        json={"username": "anonuser", "password": "mypass123"},
    )
    assert login.status_code == 200


def make_client(username, password="mypass123"):
    """注册并登录一个新用户，返回带着他 token 的客户端。"""
    client.post("/register", json={"username": username, "password": password})
    token = client.post(
        "/login", json={"username": username, "password": password}
    ).json()["access_token"]
    other = TestClient(app)
    other.headers["Authorization"] = f"Bearer {token}"
    return other


def test_new_user_sees_no_documents():
    other = make_client("otheruser")
    assert other.get("/documents").json() == []


def test_user_cannot_list_others_documents():
    client.post("/documents", json={"title": "我的", "url": U1})
    other = make_client("otheruser")
    assert other.get("/documents").json() == []

    # 反过来：自己发的文档自己看得见
    assert len(client.get("/documents").json()) == 1


def test_list_only_shows_own_documents():
    client.post("/documents", json={"title": "我的", "url": U1})
    other = make_client("otheruser")
    other.post("/documents", json={"title": "他的", "url": U2})

    mine = client.get("/documents").json()
    theirs = other.get("/documents").json()
    assert [d["title"] for d in mine] == ["我的"]
    assert [d["title"] for d in theirs] == ["他的"]


def test_user_cannot_read_others_document():
    doc_id = client.post("/documents", json={"title": "我的", "url": U1}).json()["id"]
    other = make_client("otheruser")
    resp = other.get(f"/documents/{doc_id}")
    assert resp.status_code == 404
    assert resp.json()["detail"] == "没有这一篇"


def test_user_cannot_modify_others_document():
    doc_id = client.post("/documents", json={"title": "我的", "url": U1}).json()["id"]
    other = make_client("otheruser")
    resp = other.patch(f"/documents/{doc_id}", json={"title": "被我改了"})
    assert resp.status_code == 404
    assert client.get(f"/documents/{doc_id}").json()["title"] == "我的"


def test_user_cannot_delete_others_document():
    doc_id = client.post("/documents", json={"title": "我的", "url": U1}).json()["id"]
    other = make_client("otheruser")
    resp = other.delete(f"/documents/{doc_id}")
    assert resp.status_code == 404
    assert client.get(f"/documents/{doc_id}").status_code == 200