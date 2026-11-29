import asyncio

from aiogram.fsm.storage.base import StorageKey

from bot.services.postgres_fsm_storage import PostgresFSMStorage


async def main():
    storage = PostgresFSMStorage()

    key = StorageKey(
        bot_id=123456,
        chat_id=123456,
        user_id=123456,
    )

    try:
        await storage.set_state(key, "Registration:name")
        await storage.set_data(
            key,
            {
                "name": "Test User",
                "age": 25,
            },
        )

        state = await storage.get_state(key)
        data = await storage.get_data(key)

        print("Состояние:", state)
        print("Данные:", data)

        assert state == "Registration:name"
        assert data == {"name": "Test User", "age": 25}

        print("FSM Storage работает корректно!")

    finally:
        async with __import__(
            "database.session", fromlist=["async_session_factory"]
        ).async_session_factory() as session:
            from sqlalchemy import delete
            from database.models import FSMState

            await session.execute(
                delete(FSMState).where(
                    FSMState.bot_id == key.bot_id,
                    FSMState.chat_id == key.chat_id,
                    FSMState.user_id == key.user_id,
                )
            )
            await session.commit()

        from database.session import engine
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())

