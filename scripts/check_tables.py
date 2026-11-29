import asyncio

from sqlalchemy import text

from database.session import engine


async def main():
    try:
        async with engine.connect() as connection:
            result = await connection.execute(
                text("""
                    SELECT table_name
                    FROM information_schema.tables
                    WHERE table_schema = 'public'
                    ORDER BY table_name
                """)
            )

            tables = [row[0] for row in result]

            print("Таблицы в базе данных:")
            for table in tables:
                print(f"- {table}")

    finally:
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())