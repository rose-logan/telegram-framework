import asyncio
from telethon import TelegramClient
from telethon.tl.types import User, Channel
# Импорт без создания кольцевой зависимости
# Получаем текущий клиент из глобального экземпляра TelethonWorker
# Lazy import to avoid circular dependency
async def get_client():
    """Возвращает активный TelegramClient, если он уже инициализирован.
    Импортируется внутри функции, чтобы разорвать цикл импорта.
    """
    from .client_manager import TelethonWorker
    worker = TelethonWorker._global_instance
    if worker and worker.client:
        return worker.client
    raise RuntimeError("Telegram client is not initialized yet")


# Функции получения профилей пользователей и каналов

async def get_user_profile(user_id: int) -> dict:
    """Возвращает словарь с базовой информацией о пользователе.
    Ключи: id, first_name, last_name, username, photo (url или путь), is_bot, is_verified.
    """
    client: TelegramClient = await get_client()
    user: User = await client.get_entity(user_id)
    photo = None
    if user.photo:
        photo = await client.download_profile_photo(user, file='tmp_user_photo.jpg')
    return {
        "id": user.id,
        "first_name": getattr(user, "first_name", None),
        "last_name": getattr(user, "last_name", None),
        "username": getattr(user, "username", None),
        "photo": photo,
        "is_bot": getattr(user, "bot", False),
        "is_verified": getattr(user, "verified", False),
    }

async def get_channel_profile(channel_id: int) -> dict:
    """Возвращает словарь с информацией о канале.
    Ключи: id, title, username, photo, members_count, date, description.
    """
    client: TelegramClient = await get_client()
    channel: Channel = await client.get_entity(channel_id)
    photo = None
    if getattr(channel, "photo", None):
        photo = await client.download_profile_photo(channel, file='tmp_channel_photo.jpg')
    return {
        "id": channel.id,
        "title": getattr(channel, "title", None),
        "username": getattr(channel, "username", None),
        "photo": photo,
        "members_count": getattr(channel, "participants_count", None),
        "date": getattr(channel, "date", None),
        "description": getattr(channel, "description", None),
    }

async def collect_media_stats(entity_id: int, start_date=None, end_date=None) -> dict:
    """Подсчитывает количество фото, видео и документов в чате/канале.
    Возвращает dict: {"photos": int, "videos": int, "documents": int, "total": int}.
    Параметры start_date и end_date – объекты datetime с таймзоной UTC.
    """
    client: TelegramClient = await get_client()
    entity = await client.get_entity(entity_id)
    stats = {"photos": 0, "videos": 0, "documents": 0, "total": 0}
    async for msg in client.iter_messages(entity, offset_date=end_date, reverse=True):
        if start_date and msg.date < start_date:
            break
        if msg.media:
            stats["total"] += 1
            if hasattr(msg.media, "document") and msg.media.document.mime_type.startswith("video"):
                stats["videos"] += 1
            elif hasattr(msg.media, "photo"):
                stats["photos"] += 1
            else:
                stats["documents"] += 1
    return stats
