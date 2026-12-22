"""The unit is plain words in the templates, and the location slot holds only a place."""
from pathlib import Path

import pytest
from kw_template_matcher.opm import KeywordTemplateMatcher
from ovos_bus_client.message import Message
from ovos_spec_tools.resources import read_resource_file

LOCALE = Path(__file__).resolve().parents[2] / "locale"
LANGS = sorted(p.name for p in LOCALE.iterdir() if (p / "intents").is_dir())
SKILL_ID = "ovos-skill-weather.openvoiceos"


def _slots(intent, utterance):
    """The en-US slots the keyword template transformer binds."""
    folder = LOCALE / "en-US"
    blacklist = folder / "location.blacklist"
    transformer = KeywordTemplateMatcher()
    transformer.handle_register_template(Message("ovos.intent.register.template", {
        "skill_id": SKILL_ID, "intent_name": intent, "lang": "en-US",
        "samples": read_resource_file(folder / "intents" / f"{intent}.intent"),
        "slot_blacklist": {"location": read_resource_file(blacklist)} if blacklist.is_file() else {},
    }))
    match_type = f"{SKILL_ID}:{intent}"
    return transformer._drop_blacklisted(
        transformer.matchers["en-US"][match_type].match(utterance), "en-US", match_type)


@pytest.mark.xfail(strict=True, reason="ovos-skill-weather#340")
@pytest.mark.parametrize("intent, utterance, slots", [
    ("weather", "what is the weather in london", {"location": "london"}),
    ("weather", "what's the weather in london on friday", {"location": "london"}),
    ("weather", "what is the forecast in london tomorrow", {"location": "london"}),
    ("weather", "what is the weather in new york in celsius", {"location": "new york"}),
    ("weather", "what is the weather in fahrenheit", {}),
    ("temperature", "what is the temperature in paris tomorrow in celsius", {"location": "paris"}),
    ("temperature", "what is the temperature in paris in fahrenheit", {"location": "paris"}),
    ("temperature", "what is the temperature in paris on friday", {"location": "paris"}),
    ("temperature", "what is the temperature in fahrenheit", {}),
])
def test_each_slot_holds_only_its_value(intent, utterance, slots):
    assert _slots(intent, utterance) == slots


@pytest.mark.xfail(strict=True, reason="ovos-skill-weather#340")
@pytest.mark.parametrize("lang", LANGS)
def test_no_template_has_a_free_unit_slot(lang):
    lines = [line for path in (LOCALE / lang / "intents").glob("*.intent")
             for line in read_resource_file(path)]
    assert [line for line in lines if "{unit}" in line] == []


@pytest.mark.xfail(strict=True, reason="ovos-skill-weather#342")
@pytest.mark.parametrize("lang", LANGS)
def test_each_unit_word_selects_one_unit(lang):
    unit = LOCALE / lang / "vocabulary" / "unit"
    celsius, fahrenheit = (read_resource_file(unit / f"{name}.voc") for name in ("celsius", "fahrenheit"))
    words = {word.lower() for word in read_resource_file(unit / "unit.entity")}
    assert {word.lower() for word in celsius + fahrenheit} == words
