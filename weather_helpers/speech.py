"""Spoken clock times."""
import datetime

from chronologia.spoken import spoken_time as _time


def spoken_time(dt: datetime.datetime, lang: str, use_24hour: bool = False,
                clock_only: bool = False) -> str:
    """The clock time. ``clock_only`` keeps "twelve o'clock" at noon and at
    midnight, for a sentence whose words fit a number only ("klo {time}")."""
    if use_24hour:
        return _time(lang, dt.hour, dt.minute)
    # noon and midnight have the same words without the part of the day. Polish
    # says it at each hour, because it counts the hours of a day to 24.
    twelve = dt.hour in (0, 12) and dt.minute == 0
    period = lang.startswith("pl") or twelve and not clock_only
    return _time(lang, dt.hour, dt.minute, clock="12h", style="phrase", period=period)
