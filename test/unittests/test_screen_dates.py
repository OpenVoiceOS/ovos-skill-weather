"""The dates and clock times that the skill puts on a screen, and the spoken day.

The expected texts are written by hand from the CLDR formats of each locale."""
import datetime
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest

from ovos_skill_weather import WeatherSkill
from ovos_skill_weather.weather_helpers import util

THURSDAY = datetime.datetime(2026, 12, 24, 18, 40, tzinfo=datetime.timezone.utc)


def _skill(lang, time_format="full", date_format="DMY"):
    skill = SimpleNamespace(lang=lang, time_format=time_format, date_format=date_format,
                            use_24h=time_format == "full")
    skill._format_time = lambda dt: WeatherSkill._format_time(skill, dt)
    skill._format_dt = lambda dt, incl_time=False: WeatherSkill._format_dt(skill, dt, incl_time)
    return skill


def _weather(moment):
    return SimpleNamespace(date_time=moment, chance_of_precipitation=0, temperature=5,
                           temperature_high=8, temperature_low=2,
                           condition=SimpleNamespace(animated_code=0))


@pytest.mark.parametrize("lang, order, expected", [
    ("en-US", "MDY", "Thu, Dec 24"),
    ("en-US", "DMY", "Thu, 24 Dec"),
    ("fr-FR", "DMY", "jeu. 24 déc."),
    ("de-DE", "DMY", "Do., 24. Dez."),
    # one order only
    ("fr-FR", "MDY", "jeu. 24 déc."),
    # no written date with names
    ("oc-FR", "DMY", "2026-12-24"),
])
def test_the_date(lang, order, expected):
    assert WeatherSkill._format_dt(_skill(lang, date_format=order), THURSDAY) == expected


@pytest.mark.parametrize("lang, time_format, expected", [
    ("en-US", "half", "6:40 PM"),
    ("en-US", "full", "18:40"),
    ("cs-CZ", "half", "6:40 odp."),
    ("fi-FI", "full", "18.40"),
])
def test_the_sunset_follows_the_clock_of_the_session(lang, time_format, expected):
    assert WeatherSkill._format_time(_skill(lang, time_format), THURSDAY) == expected


def test_the_current_time_stands_behind_the_date():
    text = WeatherSkill._format_dt(_skill("en-US", "half", "MDY"), THURSDAY, incl_time=True)
    assert text == "Thu, Dec 24 6:40 PM"


class _Clock(datetime.datetime):
    """A clock that stands at 18:40 UTC on 24 December 2026."""

    @classmethod
    def now(cls, tz=None):
        return THURSDAY.astimezone(tz)


@pytest.mark.parametrize("zone, expected", [
    ("Asia/Tokyo", "Fri, Dec 25 03:40"),
    ("America/New_York", "Thu, Dec 24 13:40"),
])
def test_the_current_weather_shows_the_clock_of_its_place(zone, expected):
    skill = _skill("en-US", date_format="MDY")
    skill.gui, skill.enclosure = MagicMock(), MagicMock()
    hour = util.convert_to_local_datetime("2026-12-24T12:00", zone)
    weather = SimpleNamespace(current=MagicMock(date_time=hour), daily=[_weather(hour)])
    with patch("ovos_skill_weather.datetime", _Clock):
        WeatherSkill._display_current_conditions(skill, weather, "there")
    skill.gui.__setitem__.assert_any_call("currentTimezone", expected)


@pytest.mark.parametrize("lang, time_format, expected", [
    ("en-US", "half", "6 PM"),
    ("en-US", "full", "18:00"),
    ("cs-CZ", "half", "6 odp."),
    ("da-DK", "full", "18.00"),
])
def test_the_hours_of_the_hourly_page(lang, time_format, expected):
    hours = [_weather(THURSDAY.replace(hour=hour, minute=0)) for hour in (17, 18)]
    _, values = WeatherSkill._hourly_page(_skill(lang, time_format), hours, "Lisbon")
    assert [hour["time"] for hour in values["hourlyForecast"]["hours"]] == [expected]


@pytest.mark.parametrize("lang, expected", [
    ("en-US", "Thu"), ("de-DE", "Do"), ("ru-RU", "чт"), ("oc-FR", "dijòus"),
])
def test_the_weekdays_of_the_daily_page(lang, expected):
    _, values = WeatherSkill._daily_page(_skill(lang), [_weather(THURSDAY)])
    assert values["forecast"]["all"][0]["date"] == expected


@pytest.mark.parametrize("lang, days_before, expected", [
    ("en-US", 0, "today"),
    ("en-US", 1, "yesterday"),
    ("en-US", -1, "Thursday"),
    ("de-DE", -1, "Donnerstag"),
    ("ru-RU", -1, "в четверг"),
])
def test_the_spoken_day(lang, days_before, expected):
    now = THURSDAY + datetime.timedelta(days=days_before)
    with patch.object(util, "now_local", return_value=now):
        assert util.get_speakable_day_of_week(THURSDAY, lang) == expected
