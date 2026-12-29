"""Spoken clock times."""
import datetime

from chronologia.spoken import spoken_time as _time


def spoken_time(dt: datetime.datetime, lang: str, use_24hour: bool = False) -> str:
    if use_24hour:
        return _time(lang, dt.hour, dt.minute)
    # noon and midnight have the same words without the part of the day. Polish
    # says it at each hour, because it counts the hours of a day to 24.
    period = (dt.hour in (0, 12) and dt.minute == 0) or lang.startswith("pl")
    return _time(lang, dt.hour, dt.minute, clock="12h", style="phrase", period=period)
