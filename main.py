"""doc-vault 接口"""

from typing import Annotated

from fastapi import FastAPI, HTTPException, Path, Query

from models import DocIn, DocOut, DocPatch

app = FastAPI(title="doc-vault")

docs = []


@app.get("/")
def read_root():
    return {"status": "ok"}


@app.get("/documents/{doc_id}", response_model=DocOut)
def get_doc(doc_id: Annotated[int, Path(ge=1)]):
    for d in docs:
        if d["id"] == doc_id:
            return d
    raise HTTPException(status_code=404, detail="没有这一篇")


@app.get("/documents", response_model=list[DocOut])
def list_docs(limit: Annotated[int, Query(ge=1, le=100)] = 3):
    return docs[:limit]


@app.post("/documents", response_model=DocOut, status_code=201)
def create_doc(doc: DocIn):
    new_id = max([d["id"] for d in docs], default=0) + 1
    new = {
        "id": new_id,
        "title": doc.title,
        "url": str(doc.url),
        "internal_note": "这行不该出现在返回里",
    }
    docs.append(new)
    return new


@app.patch("/documents/{doc_id}", response_model=DocOut)
def update_doc(doc_id: Annotated[int, Path(ge=1)], patch: DocPatch):
    for d in docs:
        if d["id"] == doc_id:
            if patch.title is not None:
                d["title"] = patch.title
            if patch.url is not None:
                d["url"] = str(patch.url)
            return d
    raise HTTPException(status_code=404, detail="没有这一篇")


@app.delete("/documents/{doc_id}")
def delete_doc(doc_id: Annotated[int, Path(ge=1)]):
    for d in docs:
        if d["id"] == doc_id:
            docs.remove(d)
            return {"deleted": doc_id}
    raise HTTPException(status_code=404, detail="没有这一篇")