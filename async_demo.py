"""Повышенное задание №9: асинхронный доступ именно через databases."""

import asyncio
from pathlib import Path

from databases import Database

from sqlite_demo import CREATE_TABLE

ROOT = Path(__file__).resolve().parent
DEFAULT_DB = ROOT / "data" / "async_library.db"


def make_database(db_path: Path = DEFAULT_DB) -> Database:
    db_path = db_path.resolve()
    db_path.parent.mkdir(parents=True, exist_ok=True)
    return Database("sqlite+aiosqlite:///" + db_path.as_posix())


async def create_book(database: Database, title: str, author: str, year: int) -> int:
    return await database.execute(
        query="INSERT INTO books (title, author, year) VALUES (:title, :author, :year)",
        values={"title": title, "author": author, "year": year},
    )


async def read_book(database: Database, book_id: int) -> dict | None:
    row = await database.fetch_one(
        query="SELECT id, title, author, year FROM books WHERE id = :id",
        values={"id": book_id},
    )
    return dict(row._mapping) if row is not None else None


async def find_by_author(database: Database, author: str) -> list[dict]:
    rows = await database.fetch_all(
        query="SELECT id, title, author, year FROM books WHERE author = :author ORDER BY id",
        values={"author": author},
    )
    return [dict(row._mapping) for row in rows]


async def update_book(database: Database, book_id: int, year: int) -> None:
    await database.execute(
        query="UPDATE books SET year = :year WHERE id = :id",
        values={"year": year, "id": book_id},
    )


async def delete_book(database: Database, book_id: int) -> None:
    await database.execute(
        query="DELETE FROM books WHERE id = :id", values={"id": book_id}
    )


async def main() -> None:
    # Контекстный менеджер подключает БД и закрывает соединения даже при ошибке.
    async with make_database() as database:
        await database.execute(query=CREATE_TABLE)
        # При ошибке изменения демонстрации будут отменены целиком.
        async with database.transaction():
            book_id = await create_book(database, "Мёртвые души", "Николай Гоголь", 1841)
            print("Async Create/Read:", await read_book(database, book_id))
            await update_book(database, book_id, 1842)
            print("Async Update:", await read_book(database, book_id))
        # Два независимых чтения запускаются как асинхронные задачи.
        book, books = await asyncio.gather(
            read_book(database, book_id), find_by_author(database, "Николай Гоголь")
        )
        print("Async параллельные чтения:", book, books)
        await delete_book(database, book_id)
        print("Async Delete: запись отсутствует:", await read_book(database, book_id) is None)


if __name__ == "__main__":
    asyncio.run(main())
