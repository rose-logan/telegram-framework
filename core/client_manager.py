import asyncio
import os
from PyQt6.QtCore import QThread, pyqtSignal
from telethon import TelegramClient, connection
from telethon.errors import SessionPasswordNeededError
from core.plugin_loader import load_all_plugins
import config
from telethon import functions
from PIL import Image

                
import sqlite3
from .profiles import get_user_profile, get_channel_profile, collect_media_stats

class TelethonWorker(QThread):
    # Global reference to the current worker (singleton pattern)
    _global_instance = None

    def __init__(self):
        super().__init__()
        # Register this instance globally for get_client()
        TelethonWorker._global_instance = self
        self.client = None
        self.loop = None
        self.phone = None
        self.code = None
        self.password = None
        # Инициализируем базу кэша сразу при создании воркера
        self._init_db()
        self.session_name = "default_userbot"
        self.phone_received = asyncio.Event()
        self.code_received = asyncio.Event()
        self.password_received = asyncio.Event()

    # Signal to request self profile from UI
    request_self_profile_signal = pyqtSignal()
    # Signal emitted with loaded profile dict
    profile_loaded = pyqtSignal(dict)

    # ---------- SQLite кэш ----------
    def _init_db(self):
        """Создаёт базу и таблицы, если они ещё не существуют."""
        conn = sqlite3.connect(config.DB_PATH)
        cur = conn.cursor()
        cur.execute("""
            CREATE TABLE IF NOT EXISTS chats (
                chat_id INTEGER PRIMARY KEY,
                title TEXT,
                last_msg_id INTEGER
            );
        """)
        cur.execute("""
            CREATE TABLE IF NOT EXISTS media (
                msg_id INTEGER PRIMARY KEY,
                file_path TEXT NOT NULL
            );
        """)
        conn.commit()
        conn.close()

    def _get_media_path(self, msg_id: int):
        conn = sqlite3.connect(config.DB_PATH)
        cur = conn.cursor()
        cur.execute("SELECT file_path FROM media WHERE msg_id=?", (msg_id,))
        row = cur.fetchone()
        conn.close()
        return row[0] if row else None

    def _save_media_path(self, msg_id: int, file_path: str):
        conn = sqlite3.connect(config.DB_PATH)
        cur = conn.cursor()
        cur.execute(
            "INSERT OR REPLACE INTO media (msg_id, file_path) VALUES (?, ?)",
            (msg_id, file_path)
        )
        conn.commit()
        conn.close()

    def _get_last_msg_id(self, chat_id: int):
        conn = sqlite3.connect(config.DB_PATH)
        cur = conn.cursor()
        cur.execute("SELECT last_msg_id FROM chats WHERE chat_id=?", (chat_id,))
        row = cur.fetchone()
        conn.close()
        return row[0] if row else 0

    def _update_chat_last_msg(self, chat_id: int, title: str, last_msg_id: int):
        conn = sqlite3.connect(config.DB_PATH)
        cur = conn.cursor()
        cur.execute(
            "INSERT OR REPLACE INTO chats (chat_id, title, last_msg_id) VALUES (?, ?, ?)",
            (chat_id, title, last_msg_id)
        )
        conn.commit()
        conn.close()
    log_signal = pyqtSignal(str)
    request_phone_signal = pyqtSignal()
    request_code_signal = pyqtSignal()
    request_password_signal = pyqtSignal()
    auth_success = pyqtSignal()
        # Сигнал передает: (Имя, Юзернейм, Телефон, Био/Описание, Своя ли это сессия?)
    profile_loaded = pyqtSignal(dict)
    profile_updated_success = pyqtSignal(str)
        # Сигналы для передачи данных в UI
    privacy_settings_loaded = pyqtSignal(dict)
    active_sessions_loaded = pyqtSignal(list)
        # Передает в UI: (Успешно ли подключение [True/False], Текст статуса, Пинг в мс)
    proxy_status_signal = pyqtSignal(bool, str, int)
    # В начале класса TelethonWorker
    media_downloaded = pyqtSignal(str, str) # msg_id, file_path
    # Сигнал при начале загрузки: передает msg_id
    media_loading_started = pyqtSignal(str) 

    # Сигнал при успешном окончании: передает msg_id и финальный путь к файлу
    media_loading_finished = pyqtSignal(str, str) 
        # Новый сигнал для управления шкалой прогресса в окне PyQt6
    progress_signal = pyqtSignal(int)

    # НОВЫЙ СИГНАЛ: передает список чатов в формате [(id, "Имя чата", "Последнее сообщение"), ...]
    chats_loaded = pyqtSignal(list)

    def __init__(self):
        super().__init__()
        self.client = None
        self.loop = None
        self.phone = None
        self.code = None
        self.password = None
        # Инициализируем базу кэша сразу при создании воркера
        self._init_db()
        self.session_name = "default_userbot"
        
        self.phone_received = asyncio.Event()
        self.code_received = asyncio.Event()
        self.password_received = asyncio.Event()

    def setup_account(self, session_name, phone=None):
        self.session_name = session_name
        self.phone = phone

    def run(self):
        self.loop = asyncio.new_event_loop()
        asyncio.set_event_loop(self.loop)
        self.loop.run_until_complete(self.start_bot())

    async def start_bot(self):
        # existing code unchanged

        if self.client:
            try: await self.client.disconnect()
            except: pass
            self.client = None

        self.phone_received.clear()
        self.code_received.clear()
        self.password_received.clear()

        self.log_signal.emit("Инициализация сессии: " + str(self.session_name) + "...")
        session_path = os.path.join(config.SESSIONS_DIR, self.session_name)
        
        # === ВСТАВЛЯЕМ УМНЫЙ ВЫБОР ПРОКСИ СЮДА ===
        proxy_dict = None
        p_type = getattr(config, 'PROXY_TYPE', 'Без прокси')
        p_ip = getattr(config, 'PROXY_IP', '')
        p_port = getattr(config, 'PROXY_PORT', '')

        if p_type == "SOCKS5" and p_ip and p_port:
            import socks
            proxy_dict = {
                'proxy_type': socks.SOCKS5,
                'addr': p_ip,
                'port': int(p_port),
                'username': config.PROXY_USER if config.PROXY_USER else None,
                'password': config.PROXY_PASS if config.PROXY_PASS else None
            }
            self.log_signal.emit("🌐 Запуск через SOCKS5: " + str(p_ip) + ":" + str(p_port))
            
        elif p_type == "MTProto" and p_ip and p_port:
            self.log_signal.emit("🌐 Запуск через MTProto: " + str(p_ip) + ":" + str(p_port))
            # ИСПРАВЛЕНО: Вместо password используем сохраненный config.PROXY_PASS
            self.client = TelegramClient(
                session_path, config.API_ID, config.API_HASH,
                connection=connection.ConnectionTcpMTProxyRandomizedIntermediate,
                proxy=(p_ip, int(p_port), config.PROXY_PASS)
            )

            self.log_signal.emit("🌐 Запуск через MTProto: " + str(p_ip) + ":" + str(p_port))

        else:
            self.log_signal.emit("⚡ Запуск напрямую через ваш интернет (Без прокси)")

        # Передаем готовый proxy_dict в конструктор клиента
        self.client = TelegramClient(session_path, config.API_ID, config.API_HASH, proxy=proxy_dict)
        await self.client.connect()


        if not await self.client.is_user_authorized():
            if not self.phone:
                self.request_phone_signal.emit()
                await self.phone_received.wait()
            
            try:
                await self.client.send_code_request(self.phone)
                self.request_code_signal.emit()
                await self.code_received.wait()
                await self.client.sign_in(self.phone, self.code)
            except SessionPasswordNeededError:
                self.request_password_signal.emit()
                await self.password_received.wait()
                await self.client.sign_in(password=self.password)
            except Exception as e:
                self.log_signal.emit(f"❌ Ошибка: {e}")
                return

        self.log_signal.emit(f"✅ Аккаунт [{self.session_name}] подключен!")
        self.auth_success.emit()
        # Загрузка профиля пользователя после авторизации
        asyncio.create_task(self._load_self_profile())
        # Сохраняем выбранную сессию как приоритетную
        try:
            priority_path = os.path.join(config.BASE_DIR, 'priority_session.txt')
            with open(priority_path, 'w', encoding='utf-8') as f:
                f.write(self.session_name)
        except Exception as e:
            self.log_signal.emit(f"❌ Не удалось сохранить приоритет сессии: {e}")
        
        # Подгружаем плагины автоматизации
        await load_all_plugins(self.client, self.log_signal)
        
        # СРАЗУ ПОСЛЕ СТАРТА: Запрашиваем последние 20 диалогов
        await self.fetch_dialogs()
        
        # Оставляем клиент активным; UI будет работать в отдельном потоке
        await self.client.run_until_disconnected()

    async def fetch_dialogs(self):
        try:
            chats_data = []
            async for dialog in self.client.iter_dialogs():
                last_msg = dialog.message.message if dialog.message else ""
                # Если сообщение длинное, обрезаем его для предпросмотра
                if len(last_msg) > 30: last_msg = last_msg[:30] + "..."
                chats_data.append((dialog.id, dialog.name, last_msg))
            
            # Отправляем список чатов в PyQt интерфейс
            self.chats_loaded.emit(chats_data)
        except Exception as e:
            self.log_signal.emit(f"❌ Не удалось загрузить чаты: {e}")
        # Добавьте этот сигнал к остальным в начале класса TelethonWorker

    messages_loaded = pyqtSignal(list)

    # Добавьте этот метод в конец класса TelethonWorker
    async def get_chat_history(self, chat_id):
        try:
            msgs_data = []
            # Запрашиваем последние 30 сообщений
            # Получаем ID последнего сохранённого сообщения из кэша
            last_saved_id = self._get_last_msg_id(chat_id)
            # Пропускаем сообщения, которые уже есть в базе
            async for msg in self.client.iter_messages(chat_id, limit=150):
                if msg.id <= last_saved_id:
                    continue
            async for msg in self.client.iter_messages(chat_id, limit=150):
                is_me = msg.out
                sender_name = "Вы" if is_me else "Собеседник"
                
                # Получаем имя отправителя для чужих сообщений
                if not is_me:
                    sender = await msg.get_sender()
                    if sender and hasattr(sender, 'first_name') and sender.first_name:
                        sender_name = sender.first_name

                text = msg.message or ""
                file_cache_path = None

                # Дублирование сообщений устраняется через кэш базы данных

                # Обрабатываем фото
                if msg.photo:
                    filename = f"photo_{msg.photo.id}.jpg"
                    local_path = os.path.join(config.CACHE_DIR, filename)
                    self.media_loading_started.emit(str(msg.id))
                    if not os.path.exists(local_path):
                        try:
                            await self.client.download_media(msg.photo, file=local_path)
                        except Exception as e:
                            self.log_signal.emit(f"⚠ Ошибка скачивания фото: {e}")
                            local_path = None
                    if local_path and os.path.exists(local_path):
                        file_cache_path = local_path.replace('\\', '/')
                    else:
                        file_cache_path = None
                # Обрабатываем видео (документ с mime типом video)
                elif hasattr(msg, 'document') and msg.document:
                    mime = getattr(msg.document, 'mime_type', '')
                    if mime and mime.startswith('video'):
                        filename = f"video_{msg.document.id}.mp4"
                        local_path = os.path.join(config.CACHE_DIR, filename)
                        self.media_loading_started.emit(str(msg.id))
                        if not os.path.exists(local_path):
                            try:
                                await self.client.download_media(msg.document, file=local_path)
                            except Exception as e:
                                self.log_signal.emit(f"⚠ Ошибка скачивания видео: {e}")
                                local_path = None
                        if local_path and os.path.exists(local_path):
                            file_cache_path = local_path.replace('\\', '/')
                        else:
                            file_cache_path = None
                    else:
                        file_cache_path = None
                else:
                    file_cache_path = None


                
                # Если текста нет, но это и не фото (например, документ или аудио)
                if not text and not file_cache_path:
                    text = "[Системное сообщение или медиафайл]"


                    # Передаем: (Имя, Текст, Это я?, Путь к кэшу, ID сообщения)
                msgs_data.append((sender_name, text, is_me, file_cache_path, msg.id))

            
            msgs_data.reverse()
            self.messages_loaded.emit(msgs_data)
        except Exception as e:
            self.log_signal.emit(f"❌ Не удалось загрузить историю чата: {e}")

    async def export_chat_to_html(self, chat_id, limit, allowed_types):
        """Парсит историю чата, шлет проценты в UI и открывает HTML-плитку"""
        import os
        import re
        from telethon.tl.types import MessageMediaPhoto, MessageMediaDocument
        from telethon.tl.functions.messages import ImportChatInviteRequest, CheckChatInviteRequest
        from telethon.errors import UserAlreadyParticipantError

        self.progress_signal.emit(0)
        
        # 1. Распознавание ссылок-приглашений, юзернеймов и ID
        target = chat_id
        if isinstance(chat_id, str):
            chat_id = chat_id.strip()
            if '+' in chat_id or 'joinchat/' in chat_id:
                match = re.search(r'(?:\+|joinchat/)([\w-]+)', chat_id)
                if match:
                    invite_hash = match.group(1)
                    try:
                        self.log_signal.emit("[LOG]: Проверка инвайт-ссылки...")
                        await self.client(ImportChatInviteRequest(invite_hash))
                        self.log_signal.emit("[LOG]: 🟢 Вход в закрытый канал выполнен!")
                    except UserAlreadyParticipantError:
                        pass
                    except Exception as e:
                        self.log_signal.emit(f"[LOG]: Инфо: {e}")
                    
                    try:
                        res = await self.client(CheckChatInviteRequest(invite_hash))
                        target = getattr(res, 'chat', None) or res.title
                    except:
                        target = chat_id

        # 2. Получение сущности канала
        try:
            self.log_signal.emit("[LOG]: Подключение к базе данных канала...")
            channel = await self.client.get_entity(target)
            channel_title = getattr(channel, 'title', 'Channel_Archive')
            channel_id_val = getattr(channel, 'id', 'unknown')
        except Exception as e:
            self.log_signal.emit(f"[LOG]: ❌ Ошибка доступа к каналу: {e}")
            return

        # 3. Настройка путей на диске
        base_dir = os.path.dirname(os.path.abspath(__file__))
        dump_folder = os.path.join(base_dir, "dumps", f"dump_{channel_id_val}")
        media_folder = os.path.join(dump_folder, "media")
        
        os.makedirs(media_folder, exist_ok=True)
        html_path = os.path.join(dump_folder, "index.html")

        self.log_signal.emit(f"[LOG]: Чтение сообщений (Лимит: {limit})...")
        all_messages = []
        try:
            async for message in self.client.iter_messages(channel, limit=None if limit == 0 else limit):
                all_messages.append(message)
        except Exception as e:
            self.log_signal.emit(f"[LOG]: ❌ Ошибка загрузки истории: {e}")
            return
        
        all_messages.reverse()

        # Группировка альбомов под плитки
        grouped_posts = []
        current_album = None
        for msg in all_messages:
            if msg.grouped_id:
                if current_album and current_album['grouped_id'] == msg.grouped_id:
                    current_album['messages'].append(msg)
                else:
                    current_album = {'grouped_id': msg.grouped_id, 'messages': [msg]}
                    grouped_posts.append(current_album)
            else:
                current_album = None
                grouped_posts.append({'grouped_id': None, 'messages': [msg]})

        total_posts = len(grouped_posts)
        if total_posts == 0:
            self.log_signal.emit("[LOG]: ❌ Нет доступных сообщений для дампа.")
            return

        # 4. Генерация итогового HTML
        try:
            with open(html_path, "w", encoding="utf-8") as f:
                f.write(f"""<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <title>Дамп: {channel_title}</title>
    <style>
        body {{ font-family: 'Segoe UI', sans-serif; background-color: #e7ebf0; margin: 0; padding: 20px; }}
        .chat-container {{ max-width: 700px; margin: 0 auto; background: #f4f4f5; padding: 15px; border-radius: 12px; box-shadow: 0 4px 15px rgba(0,0,0,0.1); }}
        .channel-header {{ background: #517da2; color: white; padding: 15px; border-radius: 10px; margin-bottom: 20px; text-align: center; font-size: 20px; font-weight: bold; }}
        .message-box {{ background: white; padding: 12px 15px; margin-bottom: 12px; border-radius: 10px; box-shadow: 0 1px 3px rgba(0,0,0,0.05); }}
        .message-date {{ color: #a0a0a0; font-size: 11px; display: block; margin-bottom: 5px; text-align: right; }}
        .message-text {{ font-size: 15px; color: #333; line-height: 1.4; white-space: pre-wrap; margin: 5px 0; }}
        .media-gallery {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap: 6px; margin-top: 8px; border-radius: 8px; overflow: hidden; }}
        .media-item {{ width: 100%; max-height: 380px; object-fit: contain; background-color: #fafafa; cursor: pointer; transition: transform 0.2s; }}
        .media-item:hover {{ transform: scale(1.01); }}
        .lightbox {{ display: none; position: fixed; z-index: 9999; top: 0; left: 0; width: 100%; height: 100%; background-color: rgba(0, 0, 0, 0.9); align-items: center; justify-content: center; }}
        .lightbox-content {{ max-width: 90%; max-height: 90%; border-radius: 4px; }}
        .lightbox-close {{ position: absolute; top: 20px; right: 30px; color: white; font-size: 40px; font-weight: bold; cursor: pointer; }}
    </style>
</head>
<body>
    <div class="chat-container">
        <div class="channel-header">Архив: {channel_title}</div>
""")

                for idx, post in enumerate(grouped_posts):
                    # Отправляем проценты прогресса на форму PyQt6
                    percent = int(((idx + 1) / total_posts) * 100)
                    self.progress_signal.emit(percent)

                    msgs = post['messages']
                    # Если это альбом (список сообщений), берём дату и ID первого сообщения
                    if isinstance(msgs, list):
                        first_msg = msgs[0]
                    else:
                        first_msg = msgs
                    date_str = first_msg.date.strftime("%d.%m.%Y %H:%M:%S")

                    f.write(f'        <div class="message-box">\n')
                    f.write(f'            <span class="message-date">{date_str} [ID: {first_msg.id}]</span>\n')

                    combined_text = "".join([m.text for m in post['messages'] if m.text])
                    if combined_text and "text" in allowed_types:
                        f.write(f'            <p class="message-text">{combined_text}</p>\n')

                    has_media = any(m.media for m in post['messages'])
                    if has_media:
                        f.write('            <div class="media-gallery">\n')
                        for msg in post['messages']:
                            if not msg.media: continue
                            
                            if isinstance(msg.media, MessageMediaPhoto) and "photo" in allowed_types:
                                try:
                                    local_path = os.path.join(media_folder, f"photo_{msg.photo.id}.jpg")
                                    if not os.path.exists(local_path):
                                        self.log_signal.emit(f"[Медиа]: Скачивание фото-плитки ID: {msg.id}")
                                        await self.client.download_media(msg.photo, file=local_path)
                                    rel = os.path.relpath(local_path, dump_folder).replace("\\", "/")
                                    f.write(f'                <img class="media-item" src="{rel}" onclick="openLightbox(this)">\n')
                                except Exception as img_err:
                                    self.log_signal.emit(f"[Лог]: Пропуск фото: {img_err}")
                                    
                            elif isinstance(msg.media, MessageMediaDocument) and "video" in allowed_types:
                                try:
                                    mime = msg.media.document.mime_type
                                    local_path = os.path.join(media_folder, f"doc_{msg.media.document.id}.mp4")
                                    if not os.path.exists(local_path):
                                        self.log_signal.emit(f"[Медиа]: Скачивание видео-плитки ID: {msg.id}")
                                        await self.client.download_media(msg.document, file=local_path)
                                    rel = os.path.relpath(local_path, dump_folder).replace("\\", "/")
                                    if mime and 'video' in mime:
                                        f.write(f'                <video class="media-item" src="{rel}" onclick="openLightbox(this)"></video>\n')
                                except Exception as vid_err:
                                    self.log_signal.emit(f"[Лог]: Пропуск видео: {vid_err}")
                        f.write('            </div>\n')
                    f.write(f'        </div>\n')

                # Скрипт Lightbox
                f.write("""
    </div>
    <div id="customLightbox" class="lightbox" onclick="closeLightbox()"><span class="lightbox-close">&times;</span><div id="lightboxMediaContainer" onclick="event.stopPropagation()"></div></div>
    <script>
        function openLightbox(e){const t=document.getElementById("lightboxMediaContainer");t.innerHTML="", "IMG"===e.tagName?((r=document.createElement("img")).src=e.src,r.className="lightbox-content",t.appendChild(r)):"VIDEO"===e.tagName&&((r=document.createElement("video")).src=e.src,r.className="lightbox-content",r.controls=!0,r.autoplay=!0,t.appendChild(r)),document.getElementById("customLightbox").style.display="flex"}
        function closeLightbox(){const e=document.getElementById("lightboxMediaContainer"),t=e.querySelector("video");t&&t.pause(),document.getElementById("customLightbox").style.display="none"}
    </script>
</body>
</html>
""")

                self.log_signal.emit("🎉 Дамп успешно завершен! Открытие браузера...")
                if os.path.exists(html_path):
                    os.startfile(html_path)
        except Exception as html_err:
                self.log_signal.emit(f"[LOG]: ❌ Ошибка записи HTML: {html_err}")


    # Мост для вызова из UI
    def trigger_messages_load(self, chat_id):
        if self.loop and self.client:
            asyncio.run_coroutine_threadsafe(self.get_chat_history(chat_id), loop=self.loop)

    # Функция для вызова загрузки чатов вручную из UI
    def trigger_chats_refresh(self):
        if self.loop and self.client:
            asyncio.run_coroutine_threadsafe(self.fetch_dialogs(), loop=self.loop)

    def submit_phone(self, phone):
        self.phone = phone
        if self.loop: self.loop.call_soon_threadsafe(self.phone_received.set)

    def submit_code(self, code):
        self.code = code
        if self.loop: self.loop.call_soon_threadsafe(self.code_received.set)

    def submit_password(self, password):
        self.password = password
        if self.loop: self.loop.call_soon_threadsafe(self.password_received.set)

    def trigger_plugin_reload(self):
        if self.loop and self.client:
            asyncio.run_coroutine_threadsafe(load_all_plugins(self.client, self.log_signal), loop=self.loop)

    async def send_user_message(self, chat_id, text):
        try:
            # Отправляем сообщение через Telethon
            await self.client.send_message(chat_id, text)
            # После отправки сразу обновляем историю этого чата, чтобы увидеть свое сообщение в UI
            await self.get_chat_history(chat_id)
        except Exception as e:
            self.log_signal.emit(f"❌ Ошибка отправки сообщения: {e}")

    # Синхронный мост для вызова из UI
    def trigger_message_send(self, chat_id, text):
        if self.loop and self.client:
            asyncio.run_coroutine_threadsafe(self.send_user_message(chat_id, text), loop=self.loop)

    async def send_user_file(self, chat_id, file_path):
        """Асинхронная отправка файла СТРОГО в оригинальном качестве без сжатия"""
        try:
            self.log_signal.emit(f"📤 Отправка оригинала: {os.path.basename(file_path)}...")
            # Параметр force_document=True заставляет Telegram не сжимать картинку
            await self.client.send_file(chat_id, file_path, force_document=True)
            await self.get_chat_history(chat_id)
        except Exception as e:
            self.log_signal.emit(f"❌ Ошибка отправки: {e}")

    async def download_max_photo(self, chat_id, message_id):
        """Скачивает картинку в максимальном качестве в папку загрузок и открывает её"""
        try:
            import subprocess # Нужен для открытия проводника Windows
            
            msg = await self.client.get_messages(chat_id, ids=message_id)
            if msg and msg.photo:
                # Меняем путь на нашу папку из config.py
                filename = f"telegram_original_{msg.photo.id}.jpg"
                save_path = os.path.join(config.DOWNLOADS_DIR, filename)
                
                self.log_signal.emit(f"⏳ Скачивание оригинала {msg.photo.id} в папку загрузок...")
                await self.client.download_media(msg.photo, file=save_path)
                self.log_signal.emit(f"✅ Файл сохранен: {save_path}")
                
                # Магия: открываем папку в Windows и сразу выделяем наш скачанный файл мышкой
                save_path_win = os.path.normpath(save_path)
                subprocess.Popen(f'explorer /select,"{save_path_win}"')
                # await self.get_chat_history(chat_id)
                
        except Exception as e:
            self.log_signal.emit(f"❌ Ошибка скачивания оригинала: {e}")


    # Мосты взаимодействия с UI
    def trigger_file_send(self, chat_id, file_path):
        if self.loop and self.client:
            asyncio.run_coroutine_threadsafe(self.send_user_file(chat_id, file_path), loop=self.loop)

    def trigger_max_download(self, chat_id, message_id):
        if self.loop and self.client:
            asyncio.run_coroutine_threadsafe(self.download_max_photo(chat_id, message_id), loop=self.loop)

    async def fetch_profile_info(self, chat_id=None):
        """Запрашивает данные о текущем чате или о себе, если chat_id не указан"""
        try:
            if chat_id is None:
                # Запрашиваем информацию о самом себе
                entity = await self.client.get_me()
                full_entity = await self.client(functions.users.GetFullUserRequest(id=entity.id))
                about = full_entity.full_user.about or "О себе не заполнено"
                is_me = True
            else:
                # Запрашиваем информацию о конкретном чате/пользователе
                entity = await self.client.get_entity(chat_id)
                about = ""
                photo_path = None
                try:
                    full = await self.client(functions.users.GetFullUserRequest(id=entity.id))
                    about = full.full_user.about or ""
                except:
                    try:
                        full = await self.client(functions.channels.GetFullChannelRequest(channel=entity.id))
                        about = full.full_chat.about or ""
                    except: pass
                # Попытка скачать аватарку, если есть
                if hasattr(entity, 'photo') and entity.photo:
                    try:
                        filename = f"avatar_{entity.id}.jpg"
                        local_path = os.path.join(config.CACHE_DIR, filename)
                        if not os.path.exists(local_path):
                            await self.client.download_media(entity.photo, file=local_path)
                        photo_path = local_path.replace('\\', '/')
                    except Exception as e:
                        self.log_signal.emit(f"⚠ Ошибка скачивания аватара: {e}")
                is_me = False
            # Собираем данные в удобный словарь
            data = {
                "name": f"{getattr(entity, 'first_name', '')} {getattr(entity, 'last_name', '')}".strip() or getattr(entity, 'title', 'Без имени'),
                "username": f"@{entity.username}" if entity.username else "Нет юзернейма",
                "phone": getattr(entity, 'phone', 'Скрыт или недоступен'),
                "about": about or "Описание отсутствует",
                "is_me": is_me,
                "first_name": getattr(entity, 'first_name', ''),
                "last_name": getattr(entity, 'last_name', '')
            }
            self.profile_loaded.emit(data)
        except Exception as e:
            self.log_signal.emit(f"❌ Ошибка загрузки профиля: {e}")

    async def update_my_profile(self, first_name, last_name, about):
        """Асинхронно обновляет данные вашего аккаунта в Telegram"""
        try:
            from telethon.tl.functions.account import UpdateProfileRequest
            await self.client(UpdateProfileRequest(
                first_name=first_name,
                last_name=last_name,
                about=about
            ))
            self.profile_updated_success.emit("✅ Профиль успешно обновлен в Telegram!")
            await self.fetch_profile_info() # Перезагружаем новые данные
        except Exception as e:
            self.log_signal.emit(f"❌ Ошибка обновления профиля: {e}")

    # Синхронные мосты для UI
    def trigger_profile_load(self, chat_id=None):
        if self.loop and self.client:
            asyncio.run_coroutine_threadsafe(self.fetch_profile_info(chat_id), loop=self.loop)

    def trigger_profile_update(self, first_name, last_name, about):
        if self.loop and self.client:
            asyncio.run_coroutine_threadsafe(self.update_my_profile(first_name, last_name, about), loop=self.loop)
    
    async def fetch_account_privacy(self):
        """Запрашивает текущие настройки конфиденциальности аккаунта"""
        try:
            from telethon.tl.functions.account import GetPrivacyRequest
            from telethon.tl.types import InputPrivacyKeyStatusTimestamp, InputPrivacyKeyPhoneCall, InputPrivacyKeyPhoneNumber
            
            # Запрашиваем три базовых ключа безопасности
            res_online = await self.client(GetPrivacyRequest(key=InputPrivacyKeyStatusTimestamp()))
            res_phone = await self.client(GetPrivacyRequest(key=InputPrivacyKeyPhoneNumber()))
            res_calls = await self.client(GetPrivacyRequest(key=InputPrivacyKeyPhoneCall()))
            
            # Функция для понятного перевода типов правил в текст
            def parse_rules(rules_obj):
                if not rules_obj.rules: return "Все"
                rule_type = type(rules_obj.rules[0]).__name__
                if "AllowAll" in rule_type: return "Все"
                if "AllowContacts" in rule_type: return "Мои контакты"
                if "DisallowAll" in rule_type: return "Никто"
                return "Настроено"

            data = {
                "online": parse_rules(res_online),
                "phone": parse_rules(res_phone),
                "calls": parse_rules(res_calls)
            }
            self.privacy_settings_loaded.emit(data)
        except Exception as e:
            self.log_signal.emit(f"❌ Ошибка загрузки приватности: {e}")

    async def fetch_active_sessions(self):
        """Запрашивает список всех активных устройств аккаунта"""
        try:
            from telethon.tl.functions.account import GetAuthorizationsRequest
            res = await self.client(GetAuthorizationsRequest())
            
            sessions_list = []
            for auth in res.authorizations:
                # Собираем инфо: Название устройства, ОС, IP и Гео (Страна)
                device_info = f"📱 {auth.device_model} ({auth.system_version})\n   Платформа: {auth.app_name} | IP: {auth.ip} ({auth.country})"
                sessions_list.append((auth.hash, device_info))
                
            self.active_sessions_loaded.emit(sessions_list)
        except Exception as e:
            self.log_signal.emit(f"❌ Ошибка загрузки сессий: {e}")

    async def terminate_other_telegram_sessions(self):
        """Завершает все остальные сессии кроме текущей"""
        try:
            from telethon.tl.functions.account import ResetAuthorizationRequest
            await self.client(ResetAuthorizationRequest())
            self.log_signal.emit("🔒 Все остальные устройства были успешно разлогинены!")
            await self.fetch_active_sessions() # Обновляем список
        except Exception as e:
            self.log_signal.emit(f"❌ Ошибка завершения сессий: {e}")

    # Синхронные мосты для UI
    def trigger_privacy_load(self):
        if self.loop and self.client:
            asyncio.run_coroutine_threadsafe(self.fetch_account_privacy(), loop=self.loop)

    def trigger_sessions_load(self):
        if self.loop and self.client:
            asyncio.run_coroutine_threadsafe(self.fetch_active_sessions(), loop=self.loop)

    def trigger_sessions_reset(self):
        if self.loop and self.client:
            asyncio.run_coroutine_threadsafe(self.terminate_other_telegram_sessions(), loop=self.loop)

    async def check_proxy_ping(self, p_type, ip, port, user, password):
        """Проверяет любой тип прокси на валидность и рассчитывает пинг до серверов Telegram"""
        import time
        from telethon.tl.functions.help import GetConfigRequest

        try:
            self.proxy_status_signal.emit(False, "⏳ Тестирование соединения...", 0)
            
            import tempfile
            temp_session = os.path.join(tempfile.gettempdir(), 'proxy_test_session')
            
            # Создаем тестовый клиент в зависимости от типа прокси
            # Создаем тестовый клиент в зависимости от типа прокси
            if p_type == "SOCKS5" and ip and port:
                import socks
                proxy_settings = {
                    'proxy_type': socks.SOCKS5,
                    'addr': ip,
                    'port': int(port),
                    'username': user if user else None,
                    'password': password if password else None
                }
                test_client = TelegramClient(temp_session, config.API_ID, config.API_HASH, proxy=proxy_settings)
                
            elif p_type == "MTProto" and ip and port:
                # ИСПРАВЛЕНО: для MTProto параметры proxy и connection передаются как отдельные аргументы
                test_client = TelegramClient(
                    temp_session, config.API_ID, config.API_HASH,
                    connection=connection.ConnectionTcpMTProxyRandomizedIntermediate,
                    proxy=(ip, int(port), password)
                )
            else:
                test_client = TelegramClient(temp_session, config.API_ID, config.API_HASH)


            await test_client.connect()

            # Замеряем пинг
            start_time = time.time()
            await test_client(GetConfigRequest())
            ping_ms = int((time.time() - start_time) * 1000)
            
            await test_client.disconnect()
            
            status_lbl = "🟢 Подключено (" + str(p_type) + ")"
            self.proxy_status_signal.emit(True, status_lbl, ping_ms)

        except Exception as e:
            self.proxy_status_signal.emit(False, "🔴 Ошибка связи", 0)
            self.log_signal.emit("❌ Ошибка проверки прокси: " + str(e))

    # Обновленный синхронный мост — теперь принимает еще и тип прокси p_type
    def trigger_proxy_check(self, p_type, ip, port, user, password):
        if self.loop:
            asyncio.run_coroutine_threadsafe(
                self.check_proxy_ping(p_type, ip, port, user, password), loop=self.loop
            )

