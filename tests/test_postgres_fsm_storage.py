from aiogram.fsm.storage.base import StorageKey

from bot.services.postgres_fsm_storage import PostgresFSMStorage


def test_storage_key_values_include_all_storage_dimensions():
    key = StorageKey(
        bot_id=1,
        chat_id=2,
        user_id=3,
        thread_id=4,
        business_connection_id="business",
        destiny="default",
        is_guest=False,
    )

    values = PostgresFSMStorage._key_values(key)

    assert values == {
        "bot_id": 1,
        "chat_id": 2,
        "user_id": 3,
        "thread_id": 4,
        "business_connection_id": "business",
        "destiny": "default",
        "is_guest": False,
    }
