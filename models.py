"""数据模板"""

from pydantic import BaseModel, Field, HttpUrl


class DocIn(BaseModel):
    title: str = Field(min_length=1, max_length=100)
    url: HttpUrl


class DocOut(DocIn):
    id: int


class DocPatch(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=100)
    url: HttpUrl | None = None