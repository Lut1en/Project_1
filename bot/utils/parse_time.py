import re
from datetime import timedelta

TIME_UNIT_MAP = {
    "w": "неделя",
    "d": "день",
    "h": "час",
    "m": "минута",
}


def parse_duration(duration_str: str) -> timedelta:
    matches = re.findall(r"(\d+)\s*([wdhm])", duration_str.lower())
    kwargs = {TIME_UNIT_MAP[unit]: int(value) for value, unit in matches}
    return timedelta(**kwargs)
