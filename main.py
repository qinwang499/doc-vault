"""doc-vault 接口"""

from typing import Annotated

from fastapi import FastAPI, HTTPException, Path, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from models import DocIn, DocOut, DocPatch

app = FastAPI(title="doc-vault")

docs = []

FIELD_NAMES = {
    "title": "标题",
    "url": "网址",
    "limit": "条数",
    "doc_id": "文档编号",
}

REASONS = {
    "json_invalid": "JSON 格式不正确",
    "missing": "缺少必填项",
    "string_too_short": "太短了",
    "string_too_long": "太长了",
    "url_parsing": "不是合法的网址",
    "url_scheme": "只支持 http 或 https",
    "int_parsing": "必须是整数",
    "greater_than_equal": "数值太小",
    "less_than_equal": "数值太大",
}


@app.exception_handler(RequestValidationError)
async def validation_handler(request: Request, exc: RequestValidationError):
    problems = []
    for e in exc.errors():
        last = e["loc"][-1]
        if isinstance(last, int):
            field = "请求体"
        else:
            field = FIELD_NAMES.get(last, last)
        problems.append(
            {
                "field": field,
                "reason": REASONS.get(e["type"], "不符合要求"),
            }
        )
    return JSONResponse(
        status_code=422,
        content={"detail": exc.errors(), "problems": problems},
    )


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