import asyncio

from sqlalchemy import text
from database.session import engine


async def main():
    async with engine.connect() as connection:
        result = await connection.execute(
            text("""
                SELECT
                    user_id,
                    logged_date,
                    raw_weight_kg,
                    ema_weight_kg
                FROM weight_logs
                ORDER BY id DESC
                LIMIT 5
            """)
        )

        rows = result.fetchall()

        print("ПОСЛЕДНИЕ ЗАПИСИ ВЕСА:")

        if not rows:
            print("Записей пока нет.")
        else:
            for row in rows:
                print(row)

    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
