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


class UserIn(BaseModel):
    username: str = Field(min_length=3, max_length=30)
    password: str = Field(min_length=8, max_length=72)


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    username: str

class LoginIn(BaseModel):
    username: str = Field(min_length=3, max_length=30)
    password: str = Field(min_length=8, max_length=72)


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"