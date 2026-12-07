# Project_1
Testing web-hook on VPS


# Inside .env
BOT_TOKEN -- telegram bot token
TELEGRAM_WEBHOOK_SECRET -- secret made by openssl for web-hook
HOST_IP -- ip address from WireGuard network

# Project structure
Project_1/
├── app.py                     # FastAPI, вебхук и запуск Uvicorn
├── config.py                  # Настройки приложения из .env
├── bot/
│   ├── __init__.py
│   ├── dispatcher.py          # Dispatcher и подключение роутеров
│   └── handlers/
│       ├── __init__.py
│       ├── start.py
│       └── messages.py
├── db/
│   ├── __init__.py
│   ├── base.py                # Общий DeclarativeBase для моделей
│   ├── session.py             # Асинхронный движок и фабрика сессий
│   ├── models/
│   │   ├── __init__.py        # Импорт моделей для Alembic
│   │   └── user.py            # Модель пользователя, если нужно его хранить
│   └── repositories/
│       ├── __init__.py
│       └── users.py           # Запросы к таблице пользователей
├── migrations/
│   ├── env.py                 # Настройки Alembic и подключение метаданных моделей
│   ├── script.py.mako
│   └── versions/              # Файлы миграций
├── alembic.ini                # Конфигурация Alembic без пароля
├── .env                       # Реальные настройки и секреты, не коммитить
├── .env.example               # Пример настроек без реальных секретов
├── .gitignore
├── requirements.txt
└── README.md
