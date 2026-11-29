import asyncio

from sqlalchemy import text
from database.session import engine


async def main():
    async with engine.connect() as connection:
        for table in ("fsm_states", "products"):
            result = await connection.execute(
                text("""
                    SELECT column_name, data_type
                    FROM information_schema.columns
                    WHERE table_schema = 'public'
                    AND table_name = :table
                    ORDER BY ordinal_position
                """),
                {"table": table},
            )

            print(f"\nТАБЛИЦА {table}:")
            for row in result:
                print(row[0], "-", row[1])


if __name__ == "__main__":
    asyncio.run(main())
