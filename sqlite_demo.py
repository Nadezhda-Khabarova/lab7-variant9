"""Средние задания №1, №6 и №9: SQLite, параметры запроса, CSV."""

import csv
import sqlite3
from contextlib import closing
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DEFAULT_DB = ROOT / "data" / "library.db"
DEFAULT_CSV = ROOT / "exports" / "books.csv"
CREATE_TABLE = """
CREATE TABLE IF NOT EXISTS books (
    id INTEGER PRIMARY KEY,
    title TEXT NOT NULL,
    author TEXT NOT NULL,
    year INTEGER NOT NULL CHECK (year > 0)
)
"""
SAMPLE_BOOKS = [
    (1, "Капитанская дочка", "Александр Пушкин", 1836),
    (2, "Евгений Онегин", "Александр Пушкин", 1833),
    (3, "Мёртвые души", "Николай Гоголь", 1842),
]


def create_database(db_path: Path = DEFAULT_DB) -> None:
    """Создать файл SQLite и таблицу; существующие записи сохраняются."""
    db_path.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(db_path)) as connection, connection:
        connection.execute(CREATE_TABLE)


def seed_books(db_path: Path = DEFAULT_DB) -> None:
    """Добавить примеры без дублирования при повторном запуске."""
    with closing(sqlite3.connect(db_path)) as connection, connection:
        connection.executemany(
            "INSERT INTO books (id, title, author, year) VALUES (?, ?, ?, ?) "
            "ON CONFLICT(id) DO NOTHING",
            SAMPLE_BOOKS,
        )


def find_by_author(author: str, db_path: Path = DEFAULT_DB) -> list[tuple]:
    """Значение передаётся отдельно от SQL, в параметре ?."""
    with closing(sqlite3.connect(db_path)) as connection:
        return connection.execute(
            "SELECT id, title, author, year FROM books WHERE author = ? ORDER BY id",
            (author,),
        ).fetchall()


def export_csv(db_path: Path = DEFAULT_DB, csv_path: Path = DEFAULT_CSV) -> int:
    """Экспортировать все книги с заголовком; вернуть число строк данных."""
    csv_path.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(db_path)) as connection:
        cursor = connection.execute("SELECT id, title, author, year FROM books ORDER BY id")
        # utf-8-sig позволяет Excel распознать кириллицу; newline исключает пустые строки.
        with csv_path.open("w", encoding="utf-8-sig", newline="") as output:
            writer = csv.writer(output)
            writer.writerow([column[0] for column in cursor.description])
            count = 0
            for row in cursor:
                writer.writerow(row)
                count += 1
    return count


def main() -> None:
    create_database()
    seed_books()
    print("SQLite: база и таблица созданы:", DEFAULT_DB)
    print("Параметризованный поиск по автору:")
    for book in find_by_author("Александр Пушкин"):
        print(book)
    print(f"CSV: экспортировано {export_csv()} книги в {DEFAULT_CSV}")


if __name__ == "__main__":
    main()
