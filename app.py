import os
import secrets
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

import uvicorn
from aiogram import Bot
from aiogram.client.session.aiohttp import AiohttpSession
from dotenv import load_dotenv
from fastapi import FastAPI, Header, HTTPException, Request

from bot.dispatcher import create_dispatcher

load_dotenv(Path(__file__).resolve().with_name(".env"))


def require_env(name: str) -> str:
    value = os.getenv(name)
    if not value or not value.strip():
        raise RuntimeError(f"Переменная {name} не задана или пуста")
    return value


HOST_IP = require_env("HOST_IP")
TELEGRAM_BOT_TOKEN = require_env("TELEGRAM_BOT_TOKEN")
TELEGRAM_WEBHOOK_SECRET = require_env("TELEGRAM_WEBHOOK_SECRET")


@asynccontextmanager
@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    app.state.dispatcher = create_dispatcher()
    session = AiohttpSession(proxy="socks5://127.0.0.1:1080")
    async with Bot(token=TELEGRAM_BOT_TOKEN, session=session) as bot:
        app.state.bot = bot
        yield


app = FastAPI(lifespan=lifespan)


@app.post("/telegram/webhook")
async def telegram_webhook(
    request: Request,
    update: dict,
    token: str = Header(default="", alias="X-Telegram-Bot-Api-Secret-Token"),
) -> dict[str, bool]:
    if not secrets.compare_digest(
        token.encode("utf-8"),
        TELEGRAM_WEBHOOK_SECRET.encode("utf-8"),
    ):
        raise HTTPException(status_code=403, detail="Forbidden")

    await request.app.state.dispatcher.feed_raw_update(
        request.app.state.bot,
        update,
    )
    return {"ok": True}


if __name__ == "__main__":
    uvicorn.run(app, host=HOST_IP, port=8000)
