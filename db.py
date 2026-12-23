"""数据库连接与表定义"""

import os
from collections.abc import Generator

from sqlalchemy import ForeignKey, create_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column

# 本地默认用 SQLite 文件；部署时用环境变量 DATABASE_URL 指向托管数据库。
DATABASE_URL = os.environ.get("DATABASE_URL", "sqlite:///docvault.db")

# 有些平台给的是 postgres://，SQLAlchemy 2.x 只认 postgresql://
if DATABASE_URL.startswith("postgres://"):
    DATABASE_URL = DATABASE_URL.replace("postgres://", "postgresql://", 1)

engine = create_engine(DATABASE_URL)


class Base(DeclarativeBase):
    pass


class Doc(Base):
    __tablename__ = "documents"
    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str]
    url: Mapped[str]
    owner_id: Mapped[int] = mapped_column(ForeignKey("users.id"))


class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(unique=True)
    password_hash: Mapped[str]


def get_db() -> Generator[Session, None, None]:
    """每次请求给一个数据库会话，用完自动关。"""
    with Session(engine) as session:
        yield session


Base.metadata.create_all(engine)