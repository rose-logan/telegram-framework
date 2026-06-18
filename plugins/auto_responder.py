# plugins/auto_responder.py
from telethon import events, TelegramClient

# Функция инициализации, которую автоматически вызовет наше ядро
def register(client: TelegramClient):
    
    # Обработчик только для входящих ЛИЧНЫХ сообщений (от людей, не из групп)
    @client.on(events.NewMessage(incoming=True, func=lambda e: e.is_private))
    async def my_handler(event):
        # Получаем текст сообщения
        text = event.message.message.lower()
        
        # Пример простейшей логики автоответа
        if "привет" in text or "hello" in text:
            # Имитируем чтение сообщения юзерботом
            await event.client.send_read_acknowledge(event.chat_id, event.message)
            
            # Отвечаем пользователю
            await event.reply("Привет! Это автоматический ответ от Core Engine. Мой хозяин сейчас занят, но скоро ответит. 🦾")
            
        elif "инфо" in text:
            await event.reply("Система автоматизации работает в штатном режиме. Потоки PyQt6 и Telethon стабильны.")
