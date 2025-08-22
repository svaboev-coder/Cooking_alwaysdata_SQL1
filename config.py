import os
from dotenv import load_dotenv

# Загружаем переменные окружения из .env файла
load_dotenv()

# Настройки Telegram бота
BOT_TOKEN = os.getenv('BOT_TOKEN')

# Настройки базы данных
DB_CONFIG = {
    'host': os.getenv('DB_HOST', 'localhost'),
    'port': int(os.getenv('DB_PORT', 5432)),
    'user': os.getenv('DB_USER'),
    'password': os.getenv('DB_PASSWORD'),
    'database': os.getenv('DB_NAME')
}

# Проверка обязательных переменных
if not BOT_TOKEN:
    raise ValueError("BOT_TOKEN не установлен в переменных окружения")

# Проверка настроек БД (не критично для запуска)
DB_AVAILABLE = bool(DB_CONFIG['user'] and DB_CONFIG['password'])
if not DB_AVAILABLE:
    print("⚠️  Предупреждение: Настройки базы данных неполные. Бот будет работать в демо-режиме.")

