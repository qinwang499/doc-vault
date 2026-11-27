"""数据模板（2026-11-27）"""

from pydantic import BaseModel


class DocIn(BaseModel):
    title: str
    url: str