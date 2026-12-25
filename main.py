"""doc-vault 接口"""

from pathlib import Path as FilePath
from typing import Annotated

from fastapi import Depends, FastAPI, Header, HTTPException, Path, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import select
from sqlalchemy.orm import Session

from db import Doc, User, get_db
from models import DocIn, DocOut, DocPatch, UserIn, UserOut, LoginIn, TokenOut
from security import (
    DEV_SECRET_KEY,
    SECRET_KEY,
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)

app = FastAPI(title="doc-vault")

BASE_DIR = FilePath(__file__).resolve().parent
app.mount("/ui", StaticFiles(directory=BASE_DIR / "static", html=True), name="ui")

FIELD_NAMES = {
    "title": "标题",
    "url": "网址",
    "limit": "条数",
    "doc_id": "文档编号",
    "username": "用户名",
    "password": "密码",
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


def get_current_user(
    db: Annotated[Session, Depends(get_db)],
    authorization: Annotated[str | None, Header()] = None,
) -> User:
    """从 Authorization: Bearer <token> 找到对应用户，拿不到就 401。"""
    if authorization is None or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="请先登录")

    token = authorization.removeprefix("Bearer ")
    username = decode_access_token(token)
    if username is None:
        raise HTTPException(status_code=401, detail="登录已过期，请重新登录")

    user = db.scalars(select(User).where(User.username == username)).first()
    if user is None:
        raise HTTPException(status_code=401, detail="用户不存在，请重新登录")

    return user


@app.get("/")
def read_root():
    return {
        "status": "ok",
        "env": "prod" if SECRET_KEY != DEV_SECRET_KEY else "dev",
        "ui": "/ui/",
    }


@app.get("/documents/{doc_id}", response_model=DocOut)
def get_doc(
    user: Annotated[User, Depends(get_current_user)],
    doc_id: Annotated[int, Path(ge=1)],
    db: Annotated[Session, Depends(get_db)],
):
    doc = db.get(Doc, doc_id)
    if doc is None or doc.owner_id != user.id:
        raise HTTPException(status_code=404, detail="没有这一篇")
    return doc


@app.get("/documents", response_model=list[DocOut])
def list_docs(
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
    limit: Annotated[int, Query(ge=1, le=100)] = 3,
):
    return db.scalars(
        select(Doc).where(Doc.owner_id == user.id).limit(limit)
    ).all()


@app.post("/documents", response_model=DocOut, status_code=201)
def create_doc(
    user: Annotated[User, Depends(get_current_user)],
    doc: DocIn,
    db: Annotated[Session, Depends(get_db)],
):
    new = Doc(title=doc.title, url=str(doc.url), owner_id=user.id)
    db.add(new)
    db.commit()
    db.refresh(new)
    return new


@app.patch("/documents/{doc_id}", response_model=DocOut)
def update_doc(
    user: Annotated[User, Depends(get_current_user)],
    doc_id: Annotated[int, Path(ge=1)],
    patch: DocPatch,
    db: Annotated[Session, Depends(get_db)],
):
    doc = db.get(Doc, doc_id)
    if doc is None or doc.owner_id != user.id:
        raise HTTPException(status_code=404, detail="没有这一篇")
    if patch.title is not None:
        doc.title = patch.title
    if patch.url is not None:
        doc.url = str(patch.url)
    db.commit()
    db.refresh(doc)
    return doc


@app.delete("/documents/{doc_id}")
def delete_doc(
    user: Annotated[User, Depends(get_current_user)],
    doc_id: Annotated[int, Path(ge=1)],
    db: Annotated[Session, Depends(get_db)],
):
    doc = db.get(Doc, doc_id)
    if doc is None or doc.owner_id != user.id:
        raise HTTPException(status_code=404, detail="没有这一篇")
    db.delete(doc)
    db.commit()
    return {"deleted": doc_id}


@app.post("/register", response_model=UserOut, status_code=201)
def register(
    user: UserIn,
    db: Annotated[Session, Depends(get_db)],
):
    exists = db.scalars(select(User).where(User.username == user.username)).first()
    if exists is not None:
        raise HTTPException(status_code=400, detail="用户名已被占用")

    new = User(
        username=user.username,
        password_hash=hash_password(user.password),
    )
    db.add(new)
    db.commit()
    db.refresh(new)
    return new


@app.post("/login", response_model=TokenOut)
def login(
    creds: LoginIn,
    db: Annotated[Session, Depends(get_db)],
):
    user = db.scalars(select(User).where(User.username == creds.username)).first()
    if user is None or not verify_password(creds.password, user.password_hash):
        raise HTTPException(status_code=401, detail="用户名或密码不正确")

    return TokenOut(access_token=create_access_token(user.username))