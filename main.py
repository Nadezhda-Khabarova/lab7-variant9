"""Запуск всех пяти заданий: python main.py."""

import asyncio

import async_demo
import orm_demo
import sqlite_demo


def main() -> None:
    sqlite_demo.main()
    orm_demo.main()
    asyncio.run(async_demo.main())


if __name__ == "__main__":
    main()
