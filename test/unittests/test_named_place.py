"""A question that names a place gets the forecast of that place.

Open-Meteo is replaced by a stub that answers for the coordinates and the
timezone of the request. Each temperature it sends holds the latitude and the
hour or the day of its row, so an answer shows which place and which row it
comes from. The clock is frozen at 23:30 UTC on Wednesday 4 March 2026:
Thursday 12:30 in Auckland, Wednesday 17:30 in Chicago, 13:30 in Honolulu.
"""
import datetime
from types import SimpleNamespace
from unittest import mock
from zoneinfo import ZoneInfo

import ovos_utils.time
import pytest
from ovos_bus_client.message import Message
from ovos_bus_client.session import Session
from ovos_utils.fakebus import FakeBus

import ovos_skill_weather
from ovos_skill_weather import WeatherSkill
from ovos_skill_weather.weather_helpers import openmeteo, util

NOW = datetime.datetime(2026, 3, 4, 23, 30, tzinfo=datetime.timezone.utc)

KANSAS = (38.97, -95.23, "America/Chicago")
PARIS = (48.85, 2.35, "Europe/Paris")
AUCKLAND = (-36.85, 174.76, "Pacific/Auckland")
HONOLULU = (21.31, -157.86, "Pacific/Honolulu")
PLACES = {"paris": PARIS, "auckland": AUCKLAND, "honolulu": HONOLULU}


class FrozenDatetime(datetime.datetime):
    @classmethod
    def now(cls, tz=None):
        return NOW.astimezone(tz)


def temperature(place, row):
    """The temperature of a row: an hour of the day or a day of the month."""
    return int(place[0]) * 100 + row


def geolocation(name, lang=None):
    latitude, longitude, zone = PLACES[name]
    return {"city": {"name": name.title(), "state": {"name": "", "country": {"name": ""}}},
            "coordinate": {"latitude": latitude, "longitude": longitude},
            "timezone": {"code": zone}}


def open_meteo(url, params):
    """Seven days from midnight, in the local time of the requested timezone."""
    place = (params["latitude"], params["longitude"], params["timezone"])
    now = NOW.astimezone(ZoneInfo(place[2])).replace(tzinfo=None)
    days = [now.date() + datetime.timedelta(days=n) for n in range(7)]
    hours = [datetime.datetime.combine(day, datetime.time(hour)) for day in days for hour in range(24)]
    hourly = {name: [1] * len(hours) for name in params["hourly"].split(",")}
    hourly.update(time=[hour.isoformat(timespec="minutes") for hour in hours],
                  temperature_2m=[temperature(place, hour.hour) for hour in hours])
    daily = {name: [1] * len(days) for name in params["daily"].split(",")}
    daily.update(time=[day.isoformat() for day in days],
                 temperature_2m_max=[temperature(place, day.day) for day in days],
                 sunrise=[f"{day}T07:10" for day in days],
                 sunset=[f"{day}T19:50" for day in days])
    report = {"timezone": place[2], "current_weather": {"time": now.strftime("%Y-%m-%dT%H:00")},
              "hourly": hourly, "hourly_units": {}, "daily": daily, "daily_units": {}}
    return SimpleNamespace(json=lambda: report)


@pytest.fixture(scope="module")
def skill():
    skill = WeatherSkill()
    skill._startup(FakeBus(), "ovos-skill-weather.openvoiceos")
    yield skill
    skill.shutdown()


@pytest.fixture
def ask(skill, monkeypatch):
    """Ask one question; get the parameters of the request and the first answer."""
    get = mock.Mock(side_effect=open_meteo)
    monkeypatch.setattr(openmeteo.requests, "get", get)
    monkeypatch.setattr(util, "_get_geo", geolocation)
    monkeypatch.setattr(util, "datetime", FrozenDatetime)
    monkeypatch.setattr(ovos_utils.time, "datetime", FrozenDatetime)
    # the pauses between two screens
    monkeypatch.setattr(ovos_skill_weather, "sleep", lambda seconds: None)

    def _ask(handler, utterance, location=None, device=KANSAS, **data):
        monkeypatch.setattr(ovos_utils.time, "get_config_tz", lambda: ZoneInfo(device[2]))
        latitude, longitude, zone = device
        session = Session("named-place", system_unit="metric",
                          location={"lat": latitude, "lon": longitude, "tz": zone})
        session.lang = "en-US"
        data["utterance"] = utterance
        if location:
            data["location"] = location
        message = Message("test", data, {"session": session.serialize()})
        with mock.patch.object(skill, "speak_dialog") as speak:
            result = getattr(skill, handler)(message)
        answer = speak.call_args_list[0].args[1] if speak.called else result
        return get.call_args.kwargs["params"], answer

    return _ask


def requested(params):
    return params["latitude"], params["longitude"], params["timezone"]


xfail = pytest.mark.xfail(strict=True, raises=AssertionError, reason="ovos-skill-weather#374")


@xfail
@pytest.mark.parametrize("handler, utterance", [
    ("handle_weather", "what's the weather in paris"),
    ("handle_weather", "what is the 3 day forecast for paris"),
    ("handle_weather", "what's the weekend forecast for paris"),
    ("handle_temperature", "what is the temperature in paris"),
    ("handle_is_it_windy", "is it windy in paris"),
    ("handle_weather_condition", "is it raining in paris"),
    ("handle_next_precipitation", "when will it rain in paris"),
    ("handle_humidity", "how humid is it in paris"),
    ("handle_sunrise", "when is the sunrise in paris"),
    ("handle_sunset", "when is the sunset in paris"),
])
def test_the_request_is_for_the_place_in_the_question(ask, handler, utterance):
    params, _ = ask(handler, utterance, "paris")
    assert requested(params) == PARIS


@xfail
def test_two_places_do_not_share_a_report(ask):
    question = "what is the temperature"
    answers = [ask("handle_temperature", question, place)[1]["temperature"]
               for place in ("paris", None, "paris")]
    # 00:30 in Paris, 17:30 in Kansas
    assert answers == [temperature(PARIS, 0), temperature(KANSAS, 17), temperature(PARIS, 0)]


@xfail
@pytest.mark.parametrize("device, utterance, location, day, date", [
    # Thursday the 5th in Auckland is still Wednesday the 4th in Kansas
    (KANSAS, "what's the weather today in auckland", "auckland", "today", 5),
    (KANSAS, "what's the weather tomorrow in auckland", "auckland", "friday", 6),
    (AUCKLAND, "what's the weather today in honolulu", "honolulu", "today", 4),
    (AUCKLAND, "what's the weather tomorrow in honolulu", "honolulu", "thursday", 5),
])
def test_the_day_is_the_day_of_the_place(ask, device, utterance, location, day, date):
    _, answer = ask("handle_weather", utterance, location, device)
    assert (answer["day"].lower(), answer["high_temperature"]) \
        == (day, temperature(PLACES[location], date))


@xfail
def test_the_hour_is_the_hour_of_the_place(ask):
    _, answer = ask("handle_temperature", "what is the temperature in auckland at 9 pm", "auckland")
    assert answer["temperature"] == temperature(AUCKLAND, 21)


@xfail
def test_the_report_holds_the_moments_of_the_place(ask, skill, monkeypatch):
    reports = []
    get_weather = skill._get_weather
    monkeypatch.setattr(skill, "_get_weather",
                        lambda intent: reports.append(get_weather(intent)) or reports[-1])
    ask("handle_sunset", "when is the sunset in auckland", "auckland")
    auckland = ZoneInfo("Pacific/Auckland")
    today = reports[0].daily[0]
    assert (reports[0].current.date_time, today.sunrise, today.sunset) == (
        datetime.datetime(2026, 3, 5, 12, 0, tzinfo=auckland),
        datetime.datetime(2026, 3, 5, 7, 10, tzinfo=auckland),
        datetime.datetime(2026, 3, 5, 19, 50, tzinfo=auckland))


def test_a_question_with_no_place_is_for_the_session(ask):
    params, answer = ask("handle_temperature", "what is the temperature")
    assert requested(params) == KANSAS
    assert answer["temperature"] == temperature(KANSAS, 17)


def test_the_unit_word_still_selects_the_unit(ask):
    params, _ = ask("handle_weather", "what's the weather in paris in fahrenheit", "paris",
                    unit="fahrenheit")
    assert params["temperature_unit"] == "fahrenheit"


def test_the_homescreen_is_for_the_session(ask):
    params, answer = ask("get_current_weather_homescreen", "")
    assert requested(params) == KANSAS
    assert answer["weather_temp"] == temperature(KANSAS, 17)


def test_the_homescreen_can_ask_for_coordinates(ask):
    params, _ = ask("get_current_weather_homescreen", "", lat_lon=(1.5, 2.5))
    assert requested(params) == (1.5, 2.5, "America/Chicago")
