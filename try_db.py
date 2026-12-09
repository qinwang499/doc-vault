"""试数据库：建表、存一条、查出来"""

from sqlalchemy import create_engine, select
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column

engine = create_engine("sqlite:///docvault.db")


class Base(DeclarativeBase):
    pass


class Doc(Base):
    __tablename__ = "documents"
    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str]
    url: Mapped[str]


Base.metadata.create_all(engine)

with Session(engine) as s:
    s.add(Doc(title="第一篇", url="https://a.com/1"))
    s.commit()

with Session(engine) as s:
    for d in s.scalars(select(Doc)):
        print(d.id, d.title, d.url)