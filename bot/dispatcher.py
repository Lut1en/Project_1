from aiogram import Dispatcher, Router
from aiogram.filters import CommandStart
from aiogram.types import Message


async def start_handler(message: Message) -> None:
    await message.answer("Привет! Бот работает.")


def create_dispatcher() -> Dispatcher:
    router = Router()
    router.message.register(start_handler, CommandStart())

    dispatcher = Dispatcher()
    dispatcher.include_router(router)
    return dispatcher
