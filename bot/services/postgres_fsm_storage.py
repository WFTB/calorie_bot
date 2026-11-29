import json
from typing import Any

from aiogram.fsm.state import State
from aiogram.fsm.storage.base import BaseStorage, StorageKey
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert

from database.models import FSMState
from database.session import async_session_factory


class PostgresFSMStorage(BaseStorage):
    """FSM-хранилище aiogram на базе PostgreSQL."""

    @staticmethod
    def _key_values(key: StorageKey) -> dict[str, Any]:
        return {
            "bot_id": key.bot_id,
            "chat_id": key.chat_id,
            "user_id": key.user_id,
            "thread_id": key.thread_id,
            "business_connection_id": key.business_connection_id,
            "destiny": key.destiny,
            "is_guest": key.is_guest,
        }

    async def set_state(
        self,
        key: StorageKey,
        state: str | State | None = None,
    ) -> None:
        state_value = state.state if isinstance(state, State) else state

        async with async_session_factory() as session:
            statement = insert(FSMState).values(
                **self._key_values(key),
                state=state_value,
                data={},
            )

            statement = statement.on_conflict_do_update(
                index_elements=[
                    FSMState.bot_id,
                    FSMState.chat_id,
                    FSMState.user_id,
                    FSMState.thread_id,
                    FSMState.business_connection_id,
                    FSMState.destiny,
                    FSMState.is_guest,
                ],
                set_={"state": state_value},
            )

            await session.execute(statement)
            await session.commit()

    async def get_state(self, key: StorageKey) -> str | None:
        async with async_session_factory() as session:
            result = await session.execute(
                select(FSMState.state).where(
                    *[
                        getattr(FSMState, field) == value
                        if value is not None
                        else getattr(FSMState, field).is_(None)
                        for field, value in self._key_values(key).items()
                    ]
                )
            )
            return result.scalar_one_or_none()

    async def set_data(
        self,
        key: StorageKey,
        data: dict[str, Any],
    ) -> None:
        serialized_data = json.loads(
            json.dumps(data, ensure_ascii=False, default=str)
        )

        async with async_session_factory() as session:
            statement = insert(FSMState).values(
                **self._key_values(key),
                state=None,
                data=serialized_data,
            )

            statement = statement.on_conflict_do_update(
                index_elements=[
                    FSMState.bot_id,
                    FSMState.chat_id,
                    FSMState.user_id,
                    FSMState.thread_id,
                    FSMState.business_connection_id,
                    FSMState.destiny,
                    FSMState.is_guest,
                ],
                set_={"data": serialized_data},
            )

            await session.execute(statement)
            await session.commit()

    async def get_data(self, key: StorageKey) -> dict[str, Any]:
        async with async_session_factory() as session:
            result = await session.execute(
                select(FSMState.data).where(
                    *[
                        getattr(FSMState, field) == value
                        if value is not None
                        else getattr(FSMState, field).is_(None)
                        for field, value in self._key_values(key).items()
                    ]
                )
            )

            data = result.scalar_one_or_none()
            return dict(data) if data else {}

    async def delete_state(self, key: StorageKey) -> None:
        async with async_session_factory() as session:
            from sqlalchemy import delete

            await session.execute(
                delete(FSMState).where(
                    *[
                        getattr(FSMState, field) == value
                        if value is not None
                        else getattr(FSMState, field).is_(None)
                        for field, value in self._key_values(key).items()
                    ]
                )
            )
            await session.commit()

    async def delete_data(self, key: StorageKey) -> None:
        await self.delete_state(key)

    async def update_data(
        self,
        key: StorageKey,
        data: dict[str, Any],
    ) -> dict[str, Any]:
        current = await self.get_data(key)
        current.update(data)
        await self.set_data(key, current)
        return current

    async def clear(self, key: StorageKey) -> None:
        await self.delete_state(key)

    async def close(self) -> None:
        """Соединениями управляет общий SQLAlchemy engine."""
        pass
