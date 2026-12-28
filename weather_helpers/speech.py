"""Spoken clock times."""
import datetime

from chronologia.spoken import spoken_time as _time


def spoken_time(dt: datetime.datetime, lang: str, use_24hour: bool = False) -> str:
    if use_24hour:
        return _time(lang, dt.hour, dt.minute)
    return _time(lang, dt.hour, dt.minute, clock="12h", style="phrase")
