"""Проверки реальных файлов SQLite в изолированных временных каталогах."""

import csv
import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

from sqlalchemy.orm import Session

import async_demo
import orm_demo
import sqlite_demo


class SQLiteTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.db = Path(self.directory.name) / "library.db"
        sqlite_demo.create_database(self.db)
        sqlite_demo.seed_books(self.db)

    def test_creation_and_repeated_seeding(self):
        sqlite_demo.create_database(self.db)
        sqlite_demo.seed_books(self.db)
        with closing(sqlite3.connect(self.db)) as connection:
            self.assertEqual(connection.execute("SELECT COUNT(*) FROM books").fetchone()[0], 3)

    def test_parameterized_search_and_injection(self):
        self.assertEqual(len(sqlite_demo.find_by_author("Александр Пушкин", self.db)), 2)
        self.assertEqual(sqlite_demo.find_by_author("' OR 1=1 --", self.db), [])
        self.assertEqual(sqlite_demo.find_by_author("Неизвестный автор", self.db), [])

    def test_csv_preserves_cyrillic_quotes_and_commas(self):
        title = 'Книга, "особое издание"\nВторая строка'
        with closing(sqlite3.connect(self.db)) as connection, connection:
            connection.execute(
                "INSERT INTO books VALUES (?, ?, ?, ?)", (4, title, "О'Коннор", 2000)
            )
        output = Path(self.directory.name) / "exports" / "books.csv"
        self.assertEqual(sqlite_demo.export_csv(self.db, output), 4)
        with output.open(encoding="utf-8-sig", newline="") as source:
            rows = list(csv.DictReader(source))
        self.assertEqual(list(rows[0]), ["id", "title", "author", "year"])
        self.assertEqual(rows[-1]["title"], title)
        self.assertEqual(rows[-1]["author"], "О'Коннор")

    def test_export_empty_table(self):
        with closing(sqlite3.connect(self.db)) as connection, connection:
            connection.execute("DELETE FROM books")
        output = Path(self.directory.name) / "empty.csv"
        self.assertEqual(sqlite_demo.export_csv(self.db, output), 0)
        with output.open(encoding="utf-8-sig", newline="") as source:
            self.assertEqual(list(csv.reader(source)), [["id", "title", "author", "year"]])


class ORMTests(unittest.TestCase):
    def test_crud_persists_between_sessions(self):
        with tempfile.TemporaryDirectory() as directory:
            engine = orm_demo.create_database(Path(directory) / "orm.db")
            try:
                with Session(engine) as session:
                    book = orm_demo.create_book(session, "Книга", "Автор", 2001)
                    book_id = book.id
                with Session(engine) as session:
                    self.assertEqual(orm_demo.read_book(session, book_id).title, "Книга")
                    self.assertEqual(len(orm_demo.list_books(session)), 1)
                    self.assertTrue(orm_demo.update_book(session, book_id, 2002))
                with Session(engine) as session:
                    self.assertEqual(orm_demo.read_book(session, book_id).year, 2002)
                    self.assertTrue(orm_demo.delete_book(session, book_id))
                with Session(engine) as session:
                    self.assertIsNone(orm_demo.read_book(session, book_id))
                    self.assertFalse(orm_demo.update_book(session, book_id, 2003))
                    self.assertFalse(orm_demo.delete_book(session, book_id))
            finally:
                engine.dispose()


class AsyncTests(unittest.IsolatedAsyncioTestCase):
    async def test_async_crud_and_parameters(self):
        with tempfile.TemporaryDirectory() as directory:
            database = async_demo.make_database(Path(directory) / "async.db")
            async with database:
                await database.execute(query=sqlite_demo.CREATE_TABLE)
                author = "О'Коннор"
                book_id = await async_demo.create_book(database, "Книга", author, 2001)
                self.assertEqual((await async_demo.read_book(database, book_id))["author"], author)
                self.assertEqual(len(await async_demo.find_by_author(database, author)), 1)
                self.assertEqual(await async_demo.find_by_author(database, "' OR 1=1 --"), [])
                await async_demo.update_book(database, book_id, 2002)
                self.assertEqual((await async_demo.read_book(database, book_id))["year"], 2002)
            # Новое подключение подтверждает сохранение изменений на диске.
            async with async_demo.make_database(Path(directory) / "async.db") as reopened:
                self.assertEqual((await async_demo.read_book(reopened, book_id))["year"], 2002)
                await async_demo.delete_book(reopened, book_id)
                self.assertIsNone(await async_demo.read_book(reopened, book_id))

    async def test_transaction_rolls_back_on_error(self):
        with tempfile.TemporaryDirectory() as directory:
            async with async_demo.make_database(Path(directory) / "rollback.db") as database:
                await database.execute(query=sqlite_demo.CREATE_TABLE)
                with self.assertRaises(RuntimeError):
                    async with database.transaction():
                        await async_demo.create_book(database, "Отмена", "Автор", 2001)
                        raise RuntimeError("Имитируем ошибку после вставки")
                self.assertEqual(await async_demo.find_by_author(database, "Автор"), [])


if __name__ == "__main__":
    unittest.main()
