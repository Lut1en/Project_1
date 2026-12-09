import secrets
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import uvicorn
from aiogram import Bot
from aiogram.client.session.aiohttp import AiohttpSession
from fastapi import FastAPI, Header, HTTPException, Request
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from bot.dispatcher import create_dispatcher
from config import database_url, require_env

HOST_IP = require_env("HOST_IP")
TELEGRAM_BOT_TOKEN = require_env("TELEGRAM_BOT_TOKEN")
TELEGRAM_WEBHOOK_SECRET = require_env("TELEGRAM_WEBHOOK_SECRET")


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    app.state.dispatcher = create_dispatcher()
    engine = create_async_engine(database_url, pool_pre_ping=True)
    app.state.session_factory = async_sessionmaker(engine, expire_on_commit=False)

    try:
        session = AiohttpSession(proxy="socks5://127.0.0.1:1080")
        async with Bot(token=TELEGRAM_BOT_TOKEN, session=session) as bot:
            app.state.bot = bot
            yield
    finally:
        await engine.dispose()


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
        session_factory=request.app.state.session_factory,
    )
    return {"ok": True}


if __name__ == "__main__":
    uvicorn.run(app, host=HOST_IP, port=8000)
