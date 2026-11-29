import asyncio

from sqlalchemy import text
from database.session import engine


async def main():
    async with engine.connect() as connection:
        result = await connection.execute(
            text("""
                SELECT table_name
                FROM information_schema.tables
                WHERE table_schema = 'public'
                AND table_type = 'BASE TABLE'
                ORDER BY table_name
            """)
        )

        print("ТАБЛИЦЫ:")
        for row in result:
            print(row[0])

        result = await connection.execute(
            text("""
                SELECT
                    tc.table_name,
                    kcu.column_name,
                    ccu.table_name AS foreign_table
                FROM information_schema.table_constraints tc
                JOIN information_schema.key_column_usage kcu
                    ON tc.constraint_name = kcu.constraint_name
                    AND tc.constraint_schema = kcu.constraint_schema
                JOIN information_schema.constraint_column_usage ccu
                    ON ccu.constraint_name = tc.constraint_name
                    AND ccu.constraint_schema = tc.constraint_schema
                WHERE tc.constraint_type = 'FOREIGN KEY'
                AND tc.constraint_schema = 'public'
                AND ccu.table_name = 'users'
                ORDER BY tc.table_name
            """)
        )

        print("\nСВЯЗИ С USERS:")
        for row in result:
            print(row)


if __name__ == "__main__":
    asyncio.run(main())
