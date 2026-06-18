# config.py
# Path to SQLite cache DB
import os

API_ID = 1234567  # Замените на ваш API ID (число)
API_HASH = 'a2398hggfhfddyydhg'  # Замените на ваш API HASH

# Пути к папкам
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, 'chat_cache.db')
PLUGINS_DIR = os.path.join(BASE_DIR, 'plugins')
SESSIONS_DIR = os.path.join(BASE_DIR, 'sessions')

# Создаем папки, если их нет
os.makedirs(PLUGINS_DIR, exist_ok=True)
os.makedirs(SESSIONS_DIR, exist_ok=True)

THEMES_DIR = os.path.join(BASE_DIR, 'themes')
os.makedirs(THEMES_DIR, exist_ok=True)

CACHE_DIR = os.path.join(BASE_DIR, 'cache')
os.makedirs(CACHE_DIR, exist_ok=True)

DOWNLOADS_DIR = os.path.join(BASE_DIR, 'downloads')
os.makedirs(DOWNLOADS_DIR, exist_ok=True)

# Настройки Прокси по умолчанию (заполняются из UI)
# Настройки Прокси по умолчанию (SOCKS5 / MTProto)
PROXY_TYPE = "Без прокси"
PROXY_IP = "telegram.crocnet.ru"
PROXY_PORT = "443"
PROXY_USER = ""
PROXY_PASS = "eedb556b30e8aefc3443956f9a971bdcec74656c656772616d2e63726f636e65742e7275"
