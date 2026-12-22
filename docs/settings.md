# Units and settings
<!-- agent-hint
covers: how the skill selects metric or imperial units, the units setting, a unit in the phrase, the location
source: weather_helpers/config.py, __init__.py (_get_weather_config, _get_intent_data), settingsmeta.json
generated: no
verify: python docs/check_examples.py
see: openmeteo.md
-->

The skill uses the unit system of the session. A `unit` slot in the intent match can change it for one answer.

## The unit system

`WeatherConfig.scale` reads the `units` setting first. It uses the `system_unit` of the session only when that setting is `default`. `scale` accepts `metric` or `imperial`. Any other value gives `metric`.

| Scale | Temperature | Wind speed | Precipitation |
| :--- | :--- | :--- | :--- |
| `metric` | celsius | meter per second | millimeter |
| `imperial` | fahrenheit | miles per hour | inch |

When the intent match has a `unit` slot, a "fahrenheit" word in the slot selects `imperial` for that answer. A "celsius" word in the slot has no effect, because no locale has a `celsius.voc` file (issue [#342](https://github.com/OpenVoiceOS/ovos-skill-weather/issues/342)). The `fahrenheit.voc` file in `locale/<lang>/vocabulary/unit` holds the words. In en-US, only the `weather.intent` lines that end in `in {unit}` have the slot.

## The units setting

`settingsmeta.json` defines one setting, `units`. This table gives the temperature unit of the answer:

| `units` value | Session `metric` | Session `imperial` |
| :--- | :--- | :--- |
| `default` | celsius | fahrenheit |
| `celsius` | celsius | celsius |
| `fahrenheit` | celsius | celsius |

The values `celsius` and `fahrenheit` replace the `system_unit` of the session. `scale` accepts only `metric` and `imperial`, so both values give `metric` ([#339](https://github.com/OpenVoiceOS/ovos-skill-weather/issues/339)). For Fahrenheit, keep `default` and set the system unit of OpenVoiceOS to `imperial`.

## Location

The skill asks for the forecast at the coordinates and in the timezone of the session.

A city name in the question ("what is the weather in Houston") changes the city name in the answer. It does not change the coordinates of the request, so the forecast is for the device ([#374](https://github.com/OpenVoiceOS/ovos-skill-weather/issues/374)).

When OpenStreetMap does not know the place, the skill says "An error occurred while processing a request in Weather Skill". It does not use `location_not_found.dialog` ([#393](https://github.com/OpenVoiceOS/ovos-skill-weather/issues/393)).

## Time format

Sunrise and sunset times use the 12-hour form for each `time_format` ([#335](https://github.com/OpenVoiceOS/ovos-skill-weather/issues/335)). For a sunset at 18:40:

| `time_format` | Spoken time |
| :--- | :--- |
| `full` | twenty to seven |
| `half` | twenty to seven |

---
[← Prev](days.md) · [Home](index.md) · [Next →](openmeteo.md)
