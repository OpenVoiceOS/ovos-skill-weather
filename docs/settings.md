# Units and settings
<!-- agent-hint
covers: how the skill selects metric or imperial units, the units setting, a unit in the phrase, the location
source: weather_helpers/config.py, __init__.py (_get_weather_config, _get_intent_data), settingsmeta.json
generated: no
verify: python docs/check_examples.py
see: openmeteo.md
-->

The skill uses the unit system of the session. A unit word in the question can change it for one answer.

## The unit system

`WeatherConfig.scale` reads the `units` setting first. It uses the `system_unit` of the session only when that setting is `default`. `scale` accepts `metric` or `imperial`. It reads `celsius` as `metric` and `fahrenheit` as `imperial`. Any other value gives `metric`.

| Scale | Temperature | Wind speed | Precipitation |
| :--- | :--- | :--- | :--- |
| `metric` | celsius | meter per second | millimeter |
| `imperial` | fahrenheit | miles per hour | inch |

A "fahrenheit" word in the question selects `imperial` for that answer. The skill reads it from the whole utterance, because only some templates bind the unit to a `unit` slot. A "celsius" word has no effect, because no locale has a `celsius.voc` file (issue [#342](https://github.com/OpenVoiceOS/ovos-skill-weather/issues/342)). The `fahrenheit.voc` file in `locale/<lang>/vocabulary/unit` holds the words.

## The units setting

`settingsmeta.json` defines one setting, `units`. This table gives the temperature unit of the answer:

| `units` value | Session `metric` | Session `imperial` |
| :--- | :--- | :--- |
| `default` | celsius | fahrenheit |
| `celsius` | celsius | celsius |
| `fahrenheit` | fahrenheit | fahrenheit |

One scale selects all the units, so the setting also changes the units of wind speed and precipitation.

## Location

The skill uses the coordinates and the timezone of the session. When the question names a city ("what is the weather in Houston"), the request has the coordinates and the timezone of that city. The units stay those of the session.

When OpenStreetMap does not know the place, the skill says "An error occurred while processing a request in Weather Skill". A request for a number of days or for the week gets a line from `cant_get_forecast.dialog`. The skill does not use `location_not_found.dialog` ([#393](https://github.com/OpenVoiceOS/ovos-skill-weather/issues/393)).

## Time format

The `time_format` of the session selects the clock for each time that the skill speaks or shows. For a sunset at 18:40:

| `time_format` | Spoken time |
| :--- | :--- |
| `full` | eighteen forty |
| `half` | twenty to seven |

---
[← Prev](days.md) · [Home](index.md) · [Next →](gui.md)
