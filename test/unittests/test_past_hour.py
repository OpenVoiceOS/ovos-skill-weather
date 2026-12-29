"""An hourly request reads the forecast list from its first entry on.

``WeatherReport.hourly`` starts at the current hour. A negative index would
count from the end of the list and give a forecast for a later day.
"""
import datetime
from types import SimpleNamespace

import pytest

from ovos_skill_weather.weather_helpers.weather import WeatherReport

NOW = datetime.datetime(2026, 3, 4, 21, 35)


def _hours(asked):
    """The entry for one hour and the first entry for several hours."""
    report = object.__new__(WeatherReport)
    report.hourly = list(range(48))
    intent_data = SimpleNamespace(intent_datetime=asked, location_datetime=NOW)
    return (report.get_forecast_for_hour(intent_data),
            report.get_forecast_for_multiple_hours(intent_data)[0])


@pytest.mark.parametrize("asked", [
    datetime.datetime(2026, 3, 4, 19, 30),  # "this evening", over two hours ago
    datetime.datetime(2026, 3, 4, 9, 0),    # "this morning"
    datetime.datetime(2026, 3, 4, 21, 0),   # earlier in the current hour
])
def test_a_time_before_now_is_the_current_hour(asked):
    assert _hours(asked) == (0, 0)


def test_the_present_time_is_the_next_hour():
    # "later" asks for the present time
    assert _hours(NOW) == (1, 1)


def test_a_time_ahead_is_counted_from_the_current_hour():
    # 21:35 to 23:00: entry 0 is 21:00, so 23:00 is entry 2
    assert _hours(datetime.datetime(2026, 3, 4, 23, 0)) == (2, 2)
