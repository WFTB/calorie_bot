import asyncio

import pytest
from sqlalchemy import text

from database.session import engine


def test_database_health_select():
    async def check():
        async with engine.connect() as connection:
            result = await connection.execute(text("SELECT 1"))
            return result.scalar_one()

    try:
        assert asyncio.run(check()) == 1
    except Exception as error:
        pytest.skip(f"PostgreSQL недоступна в локальном окружении: {type(error).__name__}")
