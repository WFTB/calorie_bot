import asyncio

from sqlalchemy import text
from database.session import engine


async def main():
    async with engine.begin() as connection:
        user_owned_tables = (
            "fsm_states",
            "scheduler_checkpoints",
            "food_logs",
            "weight_logs",
            "daily_summaries",
            "water_logs",
            "body_measurements",
            "training_exercises",
            "trainings",
            "goals",
            "achievements",
            "favorite_products",
            "recipes",
            "meal_templates",
            "sleep_logs",
            "step_logs",
            "products",
        )

        await connection.execute(
            text("DELETE FROM fsm_states")
        )
        await connection.execute(
            text("DELETE FROM users")
        )

        print("Пользовательские данные успешно удалены.")

        for table in user_owned_tables:
            if table == "fsm_states":
                continue
            result = await connection.execute(
                text(
                    "SELECT EXISTS "
                    "(SELECT 1 FROM pg_tables "
                    "WHERE schemaname = 'public' "
                    f"AND tablename = '{table}')"
                )
            )
            if result.scalar():
                count = await connection.execute(
                    text(f"SELECT COUNT(*) FROM {table}")
                )
                print(f"{table}: {count.scalar()} записей")

        count = await connection.execute(text("SELECT COUNT(*) FROM users"))
        print(f"users: {count.scalar()} записей")


if __name__ == "__main__":
    asyncio.run(main())
