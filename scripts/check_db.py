import asyncio

from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from database.session import engine


async def main():
    try:
        async with engine.connect() as connection:
            result = await connection.execute(
                text("""
                    SELECT
                        current_database(),
                        current_user,
                        inet_server_port()
                """)
            )

            database, user, port = result.one()

            print("Подключение успешно!")
            print(f"Database: {database}")
            print(f"User: {user}")
            print(f"Port: {port}")

    except SQLAlchemyError as error:
        print(f"Ошибка подключения: {error}")

    finally:
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
