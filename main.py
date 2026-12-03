"""doc-vault 接口"""

from fastapi import FastAPI, HTTPException

from models import DocIn,DocPatch

app = FastAPI(title="doc-vault")

docs = []


@app.get("/")
def read_root():
    return {"status": "ok"}


@app.get("/documents/{doc_id}")
def get_doc(doc_id: int):
    for d in docs:
        if d["id"] == doc_id:
            return d
    raise HTTPException(status_code=404, detail="没有这一篇")


@app.get("/documents")
def list_docs(limit: int = 3):
    return docs[:limit]


@app.post("/documents")
def create_doc(doc: DocIn):
    new_id = max([d["id"] for d in docs], default=0) + 1
    new = {"id": new_id, "title": doc.title, "url": str(doc.url)}
    docs.append(new)
    return new


@app.delete("/documents/{doc_id}")
def delete_doc(doc_id: int):
    for d in docs:
        if d["id"] == doc_id:
            docs.remove(d)
            return {"deleted": doc_id}
    raise HTTPException(status_code=404, detail="没有这一篇")

@app.patch("/documents/{doc_id}")
def update_doc(doc_id: int, patch: DocPatch):
    for d in docs:
        if d["id"] == doc_id:
            if patch.title is not None:
                d["title"] = patch.title
            if patch.url is not None:
                d["url"] = str(patch.url)
            return d
    raise HTTPException(status_code=404, detail="没有这一篇")