"""doc-vault 第一个接口（2026-11-24）"""

from fastapi import FastAPI

app = FastAPI(title="doc-vault")


@app.get("/")
def read_root():
    return {"status": "ok"}


@app.get("/documents/{doc_id}")
def get_doc(doc_id: int):
    return {"id": doc_id}