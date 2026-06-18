import os
import importlib
from telethon import TelegramClient
import config  # Импортируем наш конфиг с правильными путями

LOADED_PLUGINS = {}

async def load_all_plugins(client: TelegramClient, log_sender):
    # Берем абсолютный путь из config.py
    plugin_dir = config.PLUGINS_DIR
    
    # Очищаем старые хэндлеры перед перезагрузкой
    client.list_event_handlers().clear()
    
    # Проверяем, существует ли папка, на всякий случай
    if not os.path.exists(plugin_dir):
        log_sender.emit(f"❌ Ошибка: Папка плагинов не найдена по пути {plugin_dir}")
        return
        
    for filename in os.listdir(plugin_dir):
        if filename.endswith(".py") and not filename.startswith("__"):
            plugin_name = filename[:-3]
            # Формируем путь для импорта: telegram.plugins.имя_плагина
            module_path = f"plugins.{plugin_name}"
            
            try:
                if module_path in LOADED_PLUGINS:
                    importlib.reload(LOADED_PLUGINS[module_path])
                    log_sender.emit(f"🔄 Плагин обновлен: {plugin_name}")
                else:
                    mod = importlib.import_module(module_path)
                    LOADED_PLUGINS[module_path] = mod
                    log_sender.emit(f"🔌 Плагин загружен: {plugin_name}")
                
                if hasattr(LOADED_PLUGINS[module_path], 'register'):
                    LOADED_PLUGINS[module_path].register(client)
                    
            except Exception as e:
                log_sender.emit(f"❌ Ошибка в плагине {plugin_name}: {e}")
