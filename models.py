"""数据模板"""

from pydantic import BaseModel, Field


class DocIn(BaseModel):
    title: str = Field(min_length=1, max_length=100)
    url: str


class DocPatch(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=100)
    url: str | None = None 