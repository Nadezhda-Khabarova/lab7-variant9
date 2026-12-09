"""Повышенное задание №2: CRUD через SQLAlchemy ORM."""

from pathlib import Path

from sqlalchemy import CheckConstraint, Engine, String, URL, create_engine, select
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column

ROOT = Path(__file__).resolve().parent
DEFAULT_DB = ROOT / "data" / "orm_library.db"


class Base(DeclarativeBase):
    pass


class Book(Base):
    __tablename__ = "books"
    __table_args__ = (CheckConstraint("year > 0"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(200))
    author: Mapped[str] = mapped_column(String(200))
    year: Mapped[int]

    def __repr__(self) -> str:
        return f"Book(id={self.id}, title={self.title!r}, author={self.author!r}, year={self.year})"


def create_database(db_path: Path = DEFAULT_DB) -> Engine:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    engine = create_engine(URL.create("sqlite", database=str(db_path)))
    Base.metadata.create_all(engine)
    return engine


def create_book(session: Session, title: str, author: str, year: int) -> Book:
    book = Book(title=title, author=author, year=year)
    session.add(book)
    session.commit()
    session.refresh(book)
    return book


def read_book(session: Session, book_id: int) -> Book | None:
    return session.get(Book, book_id)


def list_books(session: Session) -> list[Book]:
    return list(session.scalars(select(Book).order_by(Book.id)))


def update_book(session: Session, book_id: int, year: int) -> bool:
    book = read_book(session, book_id)
    if book is None:
        return False
    book.year = year
    session.commit()
    return True


def delete_book(session: Session, book_id: int) -> bool:
    book = read_book(session, book_id)
    if book is None:
        return False
    session.delete(book)
    session.commit()
    return True


def main() -> None:
    engine = create_database()
    try:
        with Session(engine) as session:
            book = create_book(session, "Капитанская дочка", "Александр Пушкин", 1835)
            book_id = book.id
            print("ORM Create:", book)
            print("ORM Read:", read_book(session, book_id))
            update_book(session, book_id, 1836)
            print("ORM Update:", read_book(session, book_id))
            delete_book(session, book_id)
            print("ORM Delete: запись отсутствует:", read_book(session, book_id) is None)
            print("ORM: оставшиеся книги:", list_books(session))
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
