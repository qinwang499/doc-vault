"""数据库连接与表定义"""

from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column

DATABASE_URL = "sqlite:///docvault.db"

engine = create_engine(DATABASE_URL)


class Base(DeclarativeBase):
    pass


class Doc(Base):
    __tablename__ = "documents"
    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str]
    url: Mapped[str]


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