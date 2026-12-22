"""A sunrise or a sunset that is over is spoken in the past tense."""
import datetime
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from zoneinfo import ZoneInfo

import pytest

from ovos_skill_weather.weather_helpers import dialog as dialog_module
from ovos_skill_weather.weather_helpers.dialog import DailyDialog

LISBON = ZoneInfo("Europe/Lisbon")
LOCALE = Path(__file__).resolve().parents[2] / "locale"
PLACE = {"city": "Porto", "region": "Porto", "country": "Portugal", "timezone": "Europe/Lisbon"}


def _dialog(event, now, day=4, location=None):
    config = SimpleNamespace(lang="en-US", country="Portugal", use_24hour=False)
    intent_data = SimpleNamespace(location=location, geolocation=PLACE, config=config)
    weather = SimpleNamespace(
        date_time=datetime.datetime(2026, 3, day, tzinfo=LISBON),
        sunrise=datetime.datetime(2026, 3, day, 7, 5, tzinfo=LISBON),
        sunset=datetime.datetime(2026, 3, day, 18, 40, tzinfo=LISBON))
    dialog = DailyDialog(intent_data, weather)
    with patch.object(dialog_module, "now_local", lambda tz=None: now.astimezone(tz or LISBON)):
        getattr(dialog, f"build_{event}_dialog")()
    return dialog


AFTERNOON = datetime.datetime(2026, 3, 4, 14, 35, tzinfo=LISBON)
NIGHT = datetime.datetime(2026, 3, 4, 22, 0, tzinfo=LISBON)


@pytest.mark.xfail(strict=True, raises=AssertionError, reason="ovos-skill-weather#331")
@pytest.mark.parametrize("event, now, location, expected", [
    ("sunrise", AFTERNOON, None, "current_sunrise_past_local"),
    ("sunrise", AFTERNOON, "porto", "current_sunrise_past_location"),
    ("sunset", NIGHT, None, "current_sunset_past_local"),
    ("sunset", NIGHT, "porto", "current_sunset_past_location"),
])
def test_an_event_that_is_over_is_in_the_past_tense(event, now, location, expected):
    dialog = _dialog(event, now, location=location)
    assert dialog.name == expected
    assert dialog.data["time"]


@pytest.mark.parametrize("event, day", [("sunset", 4), ("sunrise", 5), ("sunset", 5)])
def test_an_event_to_come_names_its_day(event, day):
    dialog = _dialog(event, AFTERNOON, day=day)
    assert dialog.name == f"daily_{event}_local"
    assert dialog.data["day"]


@pytest.mark.parametrize("name", [
    f"current_{event}_past_{place}" for event in ("sunrise", "sunset")
    for place in ("local", "location")])
def test_every_locale_ships_the_past_dialog(name):
    missing = [lang.name for lang in LOCALE.iterdir()
               if not (lang / "dialog" / "current" / f"{name}.dialog").is_file()]
    assert missing == []
