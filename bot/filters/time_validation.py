from datetime import datetime
from typing import Any

from aiogram.filters import BaseFilter
from aiogram.types import Message


class ValidTimeFilter(BaseFilter):
    def __init__(self, time_format: str = "%H:%M"):
        self.time_format = time_format

    async def __call__(self, message: Message) -> bool | dict[str, Any]:
        if not message.text:
            return False

        try:
            # Attempt to parse the string into a datetime object
            parsed_dt = datetime.strptime(message.text.strip(), self.time_format)
            # Return a dictionary to inject 'parsed_time' directly into the handler
            return {"parsed_time": parsed_dt.time()}
        except ValueError:
            return False
