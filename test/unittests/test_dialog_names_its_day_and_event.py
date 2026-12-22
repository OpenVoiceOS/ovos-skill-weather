"""A dialog names the day and the sun event that its handler passes.

``DailyDialog.build_temperature_dialog`` passes ``day``, so a fixed "today"
is wrong for every other day.
"""
from pathlib import Path

import pytest
from ovos_spec_tools.resources import read_resource_file

LOCALE = Path(__file__).resolve().parents[2] / "locale"
LANGS = sorted(p.name for p in LOCALE.iterdir() if (p / "dialog").is_dir())
SUNRISE_WORD = {"ca-ES": "sortida", "oc-FR": "sortida", "fa-IR": "طلوع"}


def _lines(lang, name):
    return read_resource_file(LOCALE / lang / "dialog" / f"{name}.dialog")


@pytest.mark.xfail(strict=True, reason="ovos-skill-weather#330")
@pytest.mark.parametrize("place", ["local", "location"])
@pytest.mark.parametrize("lang", LANGS)
def test_the_high_and_low_name_the_day(lang, place):
    lines = _lines(lang, f"daily/daily_temperature_high_low_{place}")
    assert lines and all("{day}" in line for line in lines), lines


@pytest.mark.xfail(strict=True, reason="ovos-skill-weather#331")
def test_the_turkish_sunrise_names_the_time():
    lines = _lines("tr-TR", "current/current_sunrise_future_local")
    assert lines and all("{time}" in line for line in lines), lines


@pytest.mark.parametrize("lang, place", [
    pytest.param("ca-ES", "local", marks=pytest.mark.xfail(strict=True, reason="ovos-skill-weather#331")),
    pytest.param("oc-FR", "local", marks=pytest.mark.xfail(strict=True, reason="ovos-skill-weather#331")),
    pytest.param("fa-IR", "local", marks=pytest.mark.xfail(strict=True, reason="ovos-skill-weather#331")),
    pytest.param("fa-IR", "location", marks=pytest.mark.xfail(strict=True, reason="ovos-skill-weather#331")),
    ("ca-ES", "location"),
    ("oc-FR", "location"),
])
def test_a_past_sunset_is_not_a_sunrise(lang, place):
    lines = _lines(lang, f"current/current_sunset_past_{place}")
    assert lines and not [line for line in lines if SUNRISE_WORD[lang] in line]
