"""数据模板"""

from pydantic import BaseModel, ConfigDict, Field, HttpUrl


class DocIn(BaseModel):
    title: str = Field(min_length=1, max_length=100)
    url: HttpUrl


class DocOut(DocIn):
    model_config = ConfigDict(from_attributes=True)
    id: int


class DocPatch(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=100)
    url: HttpUrl | None = None