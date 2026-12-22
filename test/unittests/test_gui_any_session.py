"""The GUI frames the skill puts on the bus, and the session of each one.

ovos-gui picks the screen from ``context.session.session_id``, and reads a
frame with no session as "default", the local device. Each test sends the
message that ovos-core sends for a matched intent, so the real handler runs.

A satellite gets one page per request and its handler never sleeps. The Mark 1
faceplate and the timed cycle of three pages belong to the local device.
"""
import datetime
import json
from unittest.mock import PropertyMock, patch

import pytest
from ovos_bus_client.apis.gui import GUIInterface
from ovos_bus_client.message import Message
from ovos_bus_client.session import Session
from ovos_utils.fakebus import FakeBus

from ovos_skill_weather import WeatherSkill
from ovos_skill_weather.weather_helpers.weather import WeatherReport

SKILL_ID = "test.weather"
HELPERS = "ovos_skill_weather.weather_helpers"
NOW = datetime.datetime(2026, 3, 4, 14, 35, tzinfo=datetime.timezone.utc)

XFAIL = pytest.mark.xfail(strict=True, raises=AssertionError, reason="ovos-skill-weather#368")

CURRENT = ("weather", "what is the weather like")
ONE_DAY = ("weather", "how is the weather tomorrow")
# (intent, utterance, page, lang)
REQUESTS = [
    pytest.param("sunrise", "when is the sunrise", "SunriseSunset", "en-US", id="sunrise"),
    pytest.param("sunset", "when is the sunset", "SunriseSunset", "en-US", id="sunset"),
    pytest.param(*CURRENT, "CurrentWeather", "en-US", id="current", marks=XFAIL),
    pytest.param("weather", "what is the weather later", "HourlyForecast", "en-US", id="hourly"),
    pytest.param(*ONE_DAY, "SingleDay", "en-US", id="one_day", marks=XFAIL),
    pytest.param("weather", "what is the 3 day forecast", "DailyForecast", "en-US", id="multi_day"),
    pytest.param("weather", "what is the weekend forecast", "DailyForecast", "en-US", id="weekend"),
    # no English phrase asks for several days without a count
    pytest.param("weather", "los próximos días", "DailyForecast", "es-ES", id="week_summary"),
]


def _report():
    """An Open-Meteo report of 7 days from 2026-03-04, hourly from 14:00."""
    days = [datetime.date(2026, 3, 4) + datetime.timedelta(days=d) for d in range(7)]
    hours = [f"{day}T{hour:02}:00" for day in days for hour in range(24)][14:]
    hourly = {"temperature_2m": 15.0, "relativehumidity_2m": 70, "windspeed_10m": 10.0,
              "winddirection_10m": 270, "weathercode": 1, "shortwave_radiation": 100.0}
    daily = {"temperature_2m_max": 18.0, "temperature_2m_min": 9.0, "relativehumidity_2m": 70,
             "windspeed_10m_max": 12.0, "winddirection_10m_dominant": 270,
             "weathercode": 1, "uv_index_max": 3.0}
    return WeatherReport({
        "timezone": "UTC",
        "hourly_units": {}, "daily_units": {},
        "hourly": {"time": hours, **{k: [v] * len(hours) for k, v in hourly.items()}},
        "daily": {"time": [str(day) for day in days],
                  "sunrise": [f"{day}T07:05" for day in days],
                  "sunset": [f"{day}T18:40" for day in days],
                  **{k: [v] * len(days) for k, v in daily.items()}},
    })


class Recorder:
    """A loaded skill, the frames it puts on the bus and the sleeps it takes."""

    def __init__(self):
        self.frames = []
        self.sleeps = []
        self.skill = WeatherSkill(bus=FakeBus(), skill_id=SKILL_ID)
        self.skill.bus.on("message", self._record)

    def _record(self, frame):
        frame = json.loads(frame)
        session = frame["context"].get("session") or {}
        self.frames.append((frame["type"], session.get("session_id", "default"), frame["data"]))

    def emit(self, msg_type, session_id, data=None, lang="en-US"):
        self.frames.clear()
        self.sleeps.clear()
        self.skill.bus.emit(Message(msg_type, data or {},
                                    {"session": Session(session_id, lang=lang).serialize()}))

    def ask(self, intent, utterance, session_id, lang="en-US"):
        """Run the intent handler, and check that it ran to its end and gave a forecast."""
        self.emit(f"{SKILL_ID}:{intent}.intent", session_id, {"utterance": utterance}, lang)
        types = [msg_type for msg_type, _, _ in self.frames]
        assert types.count("mycroft.skill.handler.start") == 1
        assert types.count("mycroft.skill.handler.complete") == 1
        assert "mycroft.skill.handler.error" not in types
        dialogs = [data["meta"]["dialog"] for msg_type, _, data in self.frames
                   if msg_type in ("speak", "ovos.utterance.speak")]
        assert dialogs and "cant_get_forecast" not in dialogs

    @property
    def pages(self):
        return [(session_id, data["page_names"]) for msg_type, session_id, data in self.frames
                if msg_type == "gui.page.show"]

    @property
    def gui_sessions(self):
        return {session_id for msg_type, session_id, _ in self.frames
                if msg_type.startswith(("gui.", "mycroft.gui."))}

    @property
    def closing(self):
        return [(msg_type, session_id) for msg_type, session_id, _ in self.frames
                if msg_type in ("gui.clear.namespace", "mycroft.gui.screen.close")]

    @property
    def faceplate_drawings(self):
        return [session_id for msg_type, session_id, _ in self.frames
                if msg_type == "enclosure.weather.display"]


@pytest.fixture
def weather():
    recorder = Recorder()

    def now_local(tz=None):
        return NOW.astimezone(tz or datetime.timezone.utc)

    with patch("ovos_skill_weather.get_report", lambda config: _report()), \
            patch("ovos_skill_weather.sleep", recorder.sleeps.append), \
            patch(f"{HELPERS}.intent.now_local", now_local), \
            patch(f"{HELPERS}.util.now_local", now_local), \
            patch(f"{HELPERS}.dialog.now_local", now_local):
        yield recorder


def _local_gui(connected):
    """Whether the device that runs the skill has a GUI."""
    return patch.object(GUIInterface, "connected", new_callable=PropertyMock, return_value=connected)


@pytest.mark.parametrize("local_gui", [False, True], ids=["no_local_gui", "local_gui"])
@pytest.mark.parametrize("intent, utterance, page, lang", REQUESTS)
def test_satellite_gets_its_page_at_once(weather, intent, utterance, page, lang, local_gui):
    with _local_gui(local_gui):
        weather.ask(intent, utterance, "satellite", lang)
    assert weather.pages == [("satellite", [page])]
    assert weather.gui_sessions == {"satellite"}
    assert weather.sleeps == []
    assert weather.faceplate_drawings == []


@pytest.mark.parametrize("request_, local_gui, pages, sleeps", [
    pytest.param(CURRENT, True, ["CurrentWeather", "HourlyForecast", "DailyForecast"], [7, 7], id="current_gui"),
    pytest.param(CURRENT, False, ["CurrentWeather"], [5], id="current_no_gui"),
    pytest.param(ONE_DAY, True, ["SingleDay"], [5], id="one_day_gui"),
])
def test_local_device_keeps_the_faceplate_and_the_page_cycle(weather, request_, local_gui, pages, sleeps):
    with _local_gui(local_gui):
        weather.ask(*request_, "default")
    assert weather.pages == [("default", [page]) for page in pages]
    assert weather.sleeps == sleeps
    assert weather.faceplate_drawings == ["default"]


def test_local_device_without_gui_gets_no_one_day_page(weather):
    with _local_gui(False):
        weather.ask(*ONE_DAY, "default")
    assert weather.pages == []
    assert weather.sleeps == []


@XFAIL
def test_satellite_stop_leaves_the_local_screen(weather):
    weather.emit(f"{SKILL_ID}.stop", "satellite")
    assert weather.closing == [("gui.clear.namespace", "satellite")]
    assert weather.gui_sessions == {"satellite"}


def test_local_stop_closes_the_local_screen(weather):
    weather.emit(f"{SKILL_ID}.stop", "default")
    assert weather.closing == [("gui.clear.namespace", "default"),
                               ("mycroft.gui.screen.close", "default")]
