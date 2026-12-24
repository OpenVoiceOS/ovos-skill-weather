"""The GUI frames the skill puts on the bus, and the session of each one.

ovos-gui picks the screen from ``context.session.session_id``, and reads a
frame with no session as "default", the local device. Each test sends the
message that ovos-core sends for a matched intent, so the real handler runs.

Each session gets the same pages and the same faceplate messages. A handler
speaks and returns: the event scheduler of ovos-core runs the later steps.
"""
import datetime
import json
import time
from unittest.mock import PropertyMock, patch

import pytest
from ovos_bus_client.apis.gui import GUIInterface
from ovos_bus_client.message import Message
from ovos_bus_client.session import Session
from ovos_bus_client.util.scheduler import EventScheduler
from ovos_utils.fakebus import FakeBus

from ovos_skill_weather import WeatherSkill
from ovos_skill_weather.weather_helpers.weather import WeatherReport

SKILL_ID = "test.weather"
HELPERS = "ovos_skill_weather.weather_helpers"
# hivemind-core gives each satellite "<16 hex digits of its identity>:<its own session id>"
HIVEMIND_SESSION = "3f2a9c1b7d4e6085:default"
OTHER_HIVEMIND_SESSION = "b81d07f25c6e934a:default"
NOW = datetime.datetime(2026, 3, 4, 14, 35, tzinfo=datetime.timezone.utc)

CURRENT = ("weather", "what is the weather like")
# the current weather shows three pages, one after the other
CYCLE = ["CurrentWeather", "HourlyForecast", "DailyForecast"]
ONE_DAY = ("weather", "how is the weather tomorrow")
# the faceplate messages that put a Mark 1 back to idle
RESET = ["enclosure.eyes.blink", "enclosure.mouth.reset", "enclosure.mouth.events.activate"]
# (intent, utterance, page, lang)
REQUESTS = [
    pytest.param("sunrise", "when is the sunrise", "SunriseSunset", "en-US", id="sunrise"),
    pytest.param("sunset", "when is the sunset", "SunriseSunset", "en-US", id="sunset"),
    pytest.param(*CURRENT, "CurrentWeather", "en-US", id="current"),
    pytest.param("weather", "what is the weather later", "HourlyForecast", "en-US", id="hourly"),
    pytest.param(*ONE_DAY, "SingleDay", "en-US", id="one_day"),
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
    """A loaded skill, the frames it puts on the bus and the scheduler that it uses.

    The scheduler thread does not run: `fire` makes a step due."""

    def __init__(self, schedule_file):
        self.frames = []
        self.contexts = []
        bus = FakeBus()
        self.scheduler = EventScheduler(bus, schedule_file=str(schedule_file), autostart=False)
        self.skill = WeatherSkill(bus=bus, skill_id=SKILL_ID)
        bus.on("message", self._record)

    @property
    def pending(self):
        """The schedules that the scheduler holds."""
        return self.scheduler.all_schedules()

    def _record(self, frame):
        frame = json.loads(frame)
        session = frame["context"].get("session") or {}
        self.frames.append((frame["type"], session.get("session_id", "default"), frame["data"]))
        self.contexts.append((frame["type"], frame["context"]))

    def _run(self, action):
        self.frames.clear()
        self.contexts.clear()
        action()
        # scheduler requests are sent from a thread of the skill
        self.skill._scheduler_requests.join()

    def emit(self, msg_type, session_id, data=None, lang="en-US"):
        context = {"session": Session(session_id, lang=lang).serialize(),
                   "destination": f"{session_id}-peer"}
        self._run(lambda: self.skill.bus.emit(Message(msg_type, data or {}, context)))

    def fire(self):
        """Make the one pending step due, and let the scheduler evaluate."""
        schedule, = self.pending
        schedule.deadline = time.monotonic()
        self._run(self.scheduler.check_state)

    @property
    def delays(self):
        return [round(schedule.deadline - time.monotonic()) for schedule in self.pending]

    @property
    def faceplate(self):
        """The enclosure messages: type, session and destination."""
        return [(msg_type, context.get("session", {}).get("session_id"), context.get("destination"))
                for msg_type, context in self.contexts
                if msg_type.startswith("enclosure.") and msg_type != "enclosure.active_skill"]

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


@pytest.fixture
def weather(tmp_path):
    recorder = Recorder(tmp_path / "schedule.json")

    def now_local(tz=None):
        return NOW.astimezone(tz or datetime.timezone.utc)

    with patch("ovos_skill_weather.get_report", lambda config: _report()), \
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


@pytest.mark.parametrize("session_id", ["default", "satellite", HIVEMIND_SESSION])
def test_current_weather_pages_follow_as_scheduled_events(weather, session_id):
    weather.ask(*CURRENT, session_id)
    assert weather.pages == [(session_id, [CYCLE[0]])]
    for page in CYCLE[1:]:
        assert weather.delays == [7]
        weather.fire()
        assert weather.pages == [(session_id, [page])]
    assert weather.pending == []
    assert [kind for kind, _, _ in weather.faceplate] == RESET


@pytest.mark.parametrize("request_", [CURRENT, ONE_DAY], ids=["current", "one_day"])
def test_satellite_faceplate_messages_go_to_the_satellite(weather, request_):
    weather.ask(*request_, "satellite")
    drawn = weather.faceplate
    assert "enclosure.weather.display" in [kind for kind, _, _ in drawn]
    while weather.pending:
        weather.fire()
        drawn += weather.faceplate
    assert [kind for kind, _, _ in drawn][-3:] == RESET
    assert {(session_id, destination) for _, session_id, destination in drawn} == \
        {("satellite", "satellite-peer")}


def test_one_day_faceplate_is_reset_after_the_speech(weather):
    weather.ask(*ONE_DAY, "default")
    types = [msg_type for msg_type, _, _ in weather.frames]
    speech = [i for i, t in enumerate(types) if t in ("speak", "ovos.utterance.speak")]
    assert speech[-1] < types.index("ovos.scheduler.schedule")
    assert weather.delays == [5]
    weather.fire()
    assert [kind for kind, _, _ in weather.faceplate] == RESET


@pytest.mark.parametrize("local_gui", [False, True], ids=["no_local_gui", "local_gui"])
@pytest.mark.parametrize("request_", [CURRENT, ONE_DAY], ids=["current", "one_day"])
def test_no_wait_delays_the_first_speech(weather, request_, local_gui):
    spoken = []
    weather.skill.bus.on("speak", lambda message: spoken.append(time.monotonic()))
    with _local_gui(local_gui):
        start = time.monotonic()
        weather.ask(*request_, "default")
    assert spoken[0] - start < 2


@pytest.mark.parametrize("session_id, other", [
    ("satellite", "default"), (HIVEMIND_SESSION, OTHER_HIVEMIND_SESSION)], ids=["satellite", "hivemind"])
@pytest.mark.parametrize("cancel", ["new_question", "stop"])
def test_later_steps_are_cancelled_for_their_session_only(weather, cancel, session_id, other):
    weather.ask(*CURRENT, session_id)
    weather.ask(*CURRENT, other)
    assert len(weather.pending) == 2
    if cancel == "stop":
        weather.emit(f"{SKILL_ID}.stop", session_id)
    else:
        weather.ask("sunrise", "when is the sunrise", session_id)
    record, = [schedule.record for schedule in weather.pending]
    assert record["data"]["pages"][0][0] == "HourlyForecast"
    assert record["context"]["session"]["session_id"] == other
    assert weather.faceplate == [(kind, session_id, f"{session_id}-peer") for kind in RESET]


@pytest.mark.parametrize("session_id", ["satellite", HIVEMIND_SESSION])
def test_the_running_scheduler_shows_each_page_in_its_session(weather, session_id):
    weather.scheduler.start()
    try:
        with patch("ovos_skill_weather.PAGE_SECONDS", 0.2):
            weather.ask(*CURRENT, session_id)
            end = time.monotonic() + 10
            while (len(weather.pages) < 3 or weather.pending) and time.monotonic() < end:
                time.sleep(0.05)
    finally:
        weather.scheduler.shutdown()
    assert weather.pages == [(session_id, [page]) for page in CYCLE]
    assert [kind for kind, _, _ in weather.faceplate][-3:] == RESET
    assert {(session, destination) for _, session, destination in weather.faceplate} == \
        {(session_id, f"{session_id}-peer")}
    assert not [msg_type for msg_type, _, _ in weather.frames if msg_type.startswith("mycroft.schedule")]


def test_satellite_stop_closes_only_its_screen(weather):
    weather.emit(f"{SKILL_ID}.stop", "satellite")
    assert weather.closing == [("gui.clear.namespace", "satellite"),
                               ("mycroft.gui.screen.close", "satellite")]
    assert weather.gui_sessions == {"satellite"}


def test_local_stop_closes_the_local_screen(weather):
    weather.emit(f"{SKILL_ID}.stop", "default")
    assert weather.closing == [("gui.clear.namespace", "default"),
                               ("mycroft.gui.screen.close", "default")]
