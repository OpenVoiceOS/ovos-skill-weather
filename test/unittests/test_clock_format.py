"""Spoken clock times follow the 12- or 24-hour format of the session."""
import datetime
from types import SimpleNamespace
from unittest.mock import patch

import pytest

from ovos_skill_weather.weather_helpers import dialog as dialog_module
from ovos_skill_weather.weather_helpers.config import WeatherConfig
from ovos_skill_weather.weather_helpers.dialog import CurrentDialog, DailyDialog, HourlyDialog

MOMENT = datetime.datetime(2026, 3, 4, 18, 40)


def _spoken(builder, build, time_format):
    config = WeatherConfig({"lang": "pt-PT", "time_format": time_format,
                            "system_unit": "metric"})
    intent_data = SimpleNamespace(location=None, config=config)
    weather = SimpleNamespace(
        date_time=MOMENT, sunrise=MOMENT, sunset=MOMENT, temperature=15,
        wind_speed=3, wind_direction="north",
        determine_wind_strength=lambda unit: "light",
        condition=SimpleNamespace(description="overcast", category="clouds"))
    dialog = builder(intent_data, weather)
    with patch.object(dialog_module, "now_local", return_value=MOMENT):
        getattr(dialog, build)(*([True] if "condition" in build else []))
    return dialog.data["time"]


CASES = [
    (DailyDialog, "build_sunrise_dialog"),
    (DailyDialog, "build_sunset_dialog"),
    (CurrentDialog, "build_sunrise_dialog"),
    (CurrentDialog, "build_sunset_dialog"),
    (HourlyDialog, "build_weather_dialog"),
    (HourlyDialog, "build_condition_dialog"),
    (HourlyDialog, "build_wind_dialog"),
]


@pytest.mark.xfail(strict=True, raises=AssertionError, reason="ovos-skill-weather#335")
@pytest.mark.parametrize("builder, build", CASES)
def test_the_24_hour_format_speaks_the_24_hour_clock(builder, build):
    assert _spoken(builder, build, "full") == "dezoito e quarenta"


@pytest.mark.parametrize("builder, build", CASES)
def test_the_12_hour_format_keeps_the_12_hour_clock(builder, build):
    assert _spoken(builder, build, "half") == "sete menos vinte"
