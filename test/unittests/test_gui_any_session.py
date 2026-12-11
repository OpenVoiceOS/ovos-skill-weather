"""The skill sends GUI messages for every session; the receiving GUI decides what to show."""
from unittest.mock import MagicMock, patch

from ovos_bus_client.session import Session
from ovos_utils.fakebus import FakeBus

from ovos_skill_weather import WeatherSkill


def _skill():
    skill = WeatherSkill(bus=FakeBus(), skill_id="test.weather")
    skill.gui = MagicMock()
    return skill


def test_stop_releases_gui_for_satellite_session():
    skill = _skill()
    with patch("ovos_skill_weather.SessionManager.get", return_value=Session("satellite-1")):
        skill.stop()
    skill.gui.release.assert_called_once_with()


def test_multi_day_forecast_shown_for_satellite_session():
    skill = _skill()
    skill._display_multi_day_scalable = MagicMock()
    with patch("ovos_skill_weather.SessionManager.get", return_value=Session("satellite-1")):
        skill._display_multi_day_forecast(["day"], MagicMock())
    skill._display_multi_day_scalable.assert_called_once_with(["day"])
