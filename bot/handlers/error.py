import logging

from aiogram import Router
from aiogram.exceptions import TelegramBadRequest
from aiogram.types import ErrorEvent

router = Router()

logger = logging.getLogger(__name__)


@router.error()
async def error_handler(event: ErrorEvent):
    if isinstance(event.exception, TelegramBadRequest) and "query is too old" in str(
        event.exception
    ):
        logger.warning(f"Ignored expired callback query: {event.exception}")
        return True  # Marks error as handled so webhook returns 200 OK
    logger.exception(f"Unhandled error: {event.exception}")
