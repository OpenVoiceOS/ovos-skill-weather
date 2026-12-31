"""Spoken clock times follow the 12- or 24-hour format of the session."""
import datetime
from types import SimpleNamespace
from unittest.mock import patch

import pytest

from ovos_skill_weather.weather_helpers import dialog as dialog_module
from ovos_skill_weather.weather_helpers.config import WeatherConfig
from ovos_skill_weather.weather_helpers.dialog import CurrentDialog, DailyDialog, HourlyDialog

MOMENT = datetime.datetime(2026, 3, 4, 18, 40)


def _spoken(builder, build, time_format, lang="pt-PT", moment=MOMENT):
    config = WeatherConfig({"lang": lang, "time_format": time_format,
                            "system_unit": "metric"})
    intent_data = SimpleNamespace(location=None, config=config)
    weather = SimpleNamespace(
        date_time=moment, sunrise=moment, sunset=moment, temperature=15,
        wind_speed=3, wind_direction="north",
        determine_wind_strength=lambda unit: "light",
        condition=SimpleNamespace(description="overcast", category="clouds"))
    dialog = builder(intent_data, weather)
    with patch.object(dialog_module, "now_local", return_value=moment):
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


@pytest.mark.parametrize("builder, build", CASES)
def test_the_24_hour_format_speaks_the_24_hour_clock(builder, build):
    assert _spoken(builder, build, "full") == "dezoito e quarenta"


@pytest.mark.parametrize("builder, build", CASES)
def test_the_12_hour_format_keeps_the_12_hour_clock(builder, build):
    assert _spoken(builder, build, "half") == "sete menos vinte"


NOON = datetime.datetime(2026, 3, 4, 12)


@pytest.mark.parametrize("builder, build", CASES)
@pytest.mark.parametrize("lang, sun, hourly", [
    # "klo {time}", "{time}-kor", "klockan {time}", "{time}'da" and "в {time}
    # часов" take a number
    ("fi-FI", "kaksitoista", "keskipäivä"),
    ("hu-HU", "tizenkét óra", "dél"),
    ("sv-SE", "tolv", "tolv på eftermiddagen"),
    ("tr-TR", "on iki", "öğle"),
    ("ru-RU", "двенадцать", "полдень"),
    ("en-US", "twelve o'clock", "noon"),
    ("pl-PL", "dwunasta w południe", "dwunasta w południe"),
])
def test_the_sun_dialogs_keep_the_number_at_noon(builder, build, lang, sun, hourly):
    expected = hourly if builder is HourlyDialog else sun
    assert _spoken(builder, build, "half", lang, NOON) == expected


@pytest.mark.parametrize("lang, time_format, hour, minute, expected", [
    ("es-ES", "half", 13, 0, "la una en punto"),
    ("es-CO", "half", 13, 20, "la una y veinte"),
    ("es-CO", "half", 7, 5, "las siete y cinco"),
    ("es-ES", "half", 18, 40, "las siete menos veinte"),
    ("es-CO", "half", 18, 40, "veinte para las siete"),
    ("es-ES", "full", 1, 0, "la una"),
    ("es-CO", "full", 13, 0, "las trece horas"),
])
def test_spanish_sun_times_include_the_article(lang, time_format, hour, minute, expected):
    moment = MOMENT.replace(hour=hour, minute=minute)
    assert _spoken(DailyDialog, "build_sunrise_dialog", time_format, lang, moment) == expected
