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


def timedelta_to_units(delta: timedelta) -> dict[str, int]:
    total_minutes = int(delta.total_seconds() // 60)

    weeks, rem_minutes = divmod(total_minutes, 7 * 24 * 60)  # 10,080 mins in a week
    days, rem_minutes = divmod(rem_minutes, 24 * 60)  # 1,440 mins in a day
    hours, minutes = divmod(rem_minutes, 60)  # 60 mins in an hour

    return {
        "weeks": weeks,
        "days": days,
        "hours": hours,
        "minutes": minutes,
    }
