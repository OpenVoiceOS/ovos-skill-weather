"""A temperature unit said in the question selects the unit of the answer.

Only some templates bind the unit to a ``unit`` slot. temperature.intent
holds "[in celsius|in fahrenheit]" as plain text, so the word is read from
the utterance.
"""
import pytest
from ovos_bus_client.message import Message
from ovos_bus_client.session import Session
from ovos_utils.fakebus import FakeBus

from ovos_skill_weather import WeatherSkill


@pytest.fixture(scope="module")
def skill():
    skill = WeatherSkill()
    skill._startup(FakeBus(), "ovos-skill-weather.openvoiceos")
    yield skill
    skill.shutdown()


def _unit(skill, utterance, **slots):
    session = Session("unit-word", system_unit="metric")
    session.lang = "en-US"
    message = Message("test", {"utterance": utterance, **slots}, {"session": session.serialize()})
    return skill._get_intent_data(message).config.temperature_unit


def test_a_unit_word_outside_a_slot_selects_the_unit(skill):
    assert _unit(skill, "what is the temperature right now in fahrenheit") == "fahrenheit"


def test_a_unit_word_in_the_slot_selects_the_unit(skill):
    assert _unit(skill, "what is the weather in fahrenheit", unit="fahrenheit") == "fahrenheit"


def test_a_question_with_no_unit_word_keeps_the_unit_of_the_session(skill):
    assert _unit(skill, "what is the temperature") == "celsius"


def test_the_persian_word_for_driving_is_not_a_unit(skill):
    session = Session("unit-word-fa", system_unit="metric")
    session.lang = "fa-IR"
    message = Message("test", {"utterance": "هوا برای رانندگی چطور است"}, {"session": session.serialize()})
    assert skill._get_intent_data(message).config.temperature_unit == "celsius"


@pytest.mark.parametrize("report,args", [("_report_multi_day_forecast", (3,)), ("_report_week_summary", ())])
def test_a_forecast_of_several_days_reads_the_unit_word(skill, monkeypatch, report, args):
    asked = []
    monkeypatch.setattr(skill, "_get_weather", lambda intent: asked.append(intent.config.temperature_unit))
    session = Session("unit-word-days", system_unit="metric")
    session.lang = "en-US"
    message = Message("test", {"utterance": "what is the 3 day forecast in fahrenheit"},
                      {"session": session.serialize()})
    getattr(skill, report)(message, *args)
    assert asked == ["fahrenheit"]


def test_the_persian_word_for_fahrenheit_selects_the_unit(skill):
    session = Session("unit-word-fa-f", system_unit="metric")
    session.lang = "fa-IR"
    message = Message("test", {"utterance": "دما به فارنهایت چقدر است"}, {"session": session.serialize()})
    assert skill._get_intent_data(message).config.temperature_unit == "fahrenheit"
