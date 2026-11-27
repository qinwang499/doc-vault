"""doc-vault 第一个接口（2026-11-24）"""

from fastapi import FastAPI

app = FastAPI(title="doc-vault")


@app.get("/")
def read_root():
    return {"status": "ok"}


@app.get("/documents/{doc_id}")
def get_doc(doc_id: int):
    return {"id": doc_id}

@app.get("/documents")
def list_docs(limit: int = 3):
    fake = [
        {"id": 1, "title": "FastAPI 入门"},
        {"id": 2, "title": "Pydantic 校验"},
        {"id": 3, "title": "SQLite 入门"},
        {"id": 4, "title": "JWT 鉴权"},
        {"id": 5, "title": "部署上线"},
    ]
    return fake[:limit]