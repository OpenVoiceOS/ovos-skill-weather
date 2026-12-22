"""A routed request also needs the word and the slot value its handler reads.

``voc_match`` picks the condition and the high or low temperature by whole
words, and ``<slot>.blacklist`` (OVOS-INTENT-2 §4.3) lists the values that must
not bind to a slot.
"""
import re
from pathlib import Path

import pytest
from kw_template_matcher.opm import KeywordTemplateMatcher
from ovos_bus_client.message import Message
from ovos_spec_tools.resources import read_resource_file

LOCALE = Path(__file__).resolve().parents[2] / "locale"
SKILL_ID = "ovos-skill-weather.openvoiceos"


def _voc_match(lang, voc, utterance):
    words = read_resource_file(LOCALE / lang / "vocabulary" / voc)
    return any(re.search(rf"\b{re.escape(w)}\b", utterance, re.IGNORECASE) for w in words)


@pytest.mark.parametrize("lang, voc, utterance", [
    pytest.param("es-CO", "weather_condition_intent/rain_report.voc", "Llevo sombrilla hoy", marks=pytest.mark.xfail(strict=True, reason="ovos-skill-weather#350")),
    pytest.param("da-DK", "weather_condition_intent/clear_report.voc", "Skinner solen på lørdag", marks=pytest.mark.xfail(strict=True, reason="ovos-skill-weather#353")),
    pytest.param("fr-FR", "temperature/low.voc", "Quelle sera la minimale cette nuit", marks=pytest.mark.xfail(strict=True, reason="ovos-skill-weather#351")),
    pytest.param("fr-FR", "temperature/high.voc", "quelle sera la température maximale demain", marks=pytest.mark.xfail(strict=True, reason="ovos-skill-weather#351")),
])
def test_the_answer_vocabulary_has_the_word(lang, voc, utterance):
    assert _voc_match(lang, voc, utterance)


def _location(lang, intent, utterance):
    """The location the keyword template transformer binds."""
    folder = LOCALE / lang
    blacklist = folder / "location.blacklist"
    transformer = KeywordTemplateMatcher()
    transformer.handle_register_template(Message("ovos.intent.register.template", {
        "skill_id": SKILL_ID, "intent_name": intent, "lang": lang,
        "samples": read_resource_file(folder / "intents" / f"{intent}.intent"),
        "slot_blacklist": {"location": read_resource_file(blacklist)} if blacklist.is_file() else {},
    }))
    match_type = f"{SKILL_ID}:{intent}"
    entities = transformer.matchers[lang][match_type].match(utterance)
    return transformer._drop_blacklisted(entities, lang, match_type).get("location")


@pytest.mark.parametrize("intent, utterance, location", [
    pytest.param("sunrise", "hvornår står solen op i morgen", None, marks=pytest.mark.xfail(strict=True, reason="ovos-skill-weather#333")),
    pytest.param("sunset", "hvornår går solen ned i dag", None, marks=pytest.mark.xfail(strict=True, reason="ovos-skill-weather#333")),
    pytest.param("sunset", "hvornår går solen ned i aften", None, marks=pytest.mark.xfail(strict=True, reason="ovos-skill-weather#333")),
    ("sunrise", "hvornår står solen op i odense", "odense"),
    pytest.param("sunrise", "hvornår står solen op i morgen i odense", "odense", marks=pytest.mark.xfail(strict=True, reason="ovos-skill-weather#333")),
    pytest.param("sunset", "hvornår går solen ned i morgen i aalborg", "aalborg", marks=pytest.mark.xfail(strict=True, reason="ovos-skill-weather#333")),
])
def test_a_danish_time_is_not_a_location(intent, utterance, location):
    assert _location("da-DK", intent, utterance) == location


@pytest.mark.xfail(strict=True, reason="ovos-skill-weather#363")
def test_the_danish_overnight_low_is_not_a_price():
    lines = read_resource_file(LOCALE / "da-DK" / "intents" / "temperature.intent")
    assert [line for line in lines if re.search(r"\bpris\b", line)] == []
