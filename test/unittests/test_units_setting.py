"""Each value that the units setting offers selects its temperature unit."""
import json
from pathlib import Path

import pytest

from ovos_skill_weather.weather_helpers.config import WeatherConfig

SETTINGS = Path(__file__).resolve().parents[2] / "settingsmeta.json"


@pytest.mark.parametrize("value, unit", [
    pytest.param("fahrenheit", "fahrenheit", marks=pytest.mark.xfail(
        strict=True, raises=AssertionError, reason="ovos-skill-weather#339")),
    ("celsius", "celsius"),
    # the unit systems of the session
    ("imperial", "fahrenheit"),
    ("metric", "celsius"),
])
def test_the_setting_selects_the_temperature_unit(value, unit):
    assert WeatherConfig({"system_unit": value}).temperature_unit == unit


def test_the_values_above_are_the_values_the_setting_offers():
    fields = json.loads(SETTINGS.read_text())["skillMetadata"]["sections"][0]["fields"]
    options = next(f["options"] for f in fields if f.get("name") == "units")
    assert [o.split("|")[1] for o in options.split(";")] == ["default", "celsius", "fahrenheit"]
