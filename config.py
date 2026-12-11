import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().with_name(".env"))


def require_env(name: str) -> str:
    value = os.getenv(name)
    if not value or not value.strip():
        raise RuntimeError(f"Variable {name} was not set or is empty!")
    return value


bot_user = require_env("BOT_USER")
bot_pass = require_env("BOT_PASS")
bot_db = require_env("BOT_DB")
pg_host = require_env("PG_HOST")
redis_url = require_env("REDIS_URL")

database_url = f"postgresql+asyncpg://{bot_user}:{bot_pass}@{pg_host}/{bot_db}"
