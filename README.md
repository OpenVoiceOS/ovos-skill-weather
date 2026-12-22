# <img src='https://rawgithub.com/FortAwesome/Font-Awesome/master/svgs/solid/sun.svg' card_color='#FEE255' width='50' height='50' style='vertical-align:bottom'/> Weather
<!-- agent-hint
covers: what the skill does, install, a quickstart and the docs link table
source: pyproject.toml
generated: no
verify: python docs/check_examples.py
see: docs/index.md
-->

An OVOS skill that speaks the current weather, forecasts, temperatures, wind, humidity, rain, sunrise and sunset. The data comes from [Open-Meteo](https://open-meteo.com). The skill needs no API key and no user account.

## Install

```bash
uv pip install --prerelease=allow ovos-skill-weather
```

Run the command in the Python environment that runs OVOS, then restart OVOS. These pages describe the pre-release. The stable release on PyPI is older and needs `ovos-workshop` below 8.

OVOS loads the skill through the `opm.skill` entry point `ovos-skill-weather.openvoiceos`.

## Quickstart

With a forecast that has the sunset at 18:40, the skill fills the slot of its answer like this:

```text
"when is the sunset" -> time = twenty to seven
```

The skill selects a line of `daily_sunset_local.dialog`, for example "the sun will set at twenty to seven today". After the sunset, the answer stays in the future tense ([#331](https://github.com/OpenVoiceOS/ovos-skill-weather/issues/331)).

A city name in a question does not change the forecast: the skill asks for the weather at the device ([#374](https://github.com/OpenVoiceOS/ovos-skill-weather/issues/374)).

## Documentation

| Page | Contents |
| :--- | :--- |
| [Phrases for each intent](docs/usage.md) | example phrases and the intent that each one starts |
| [How the skill speaks the day](docs/days.md) | today, the weekday, and the letter case |
| [Units and settings](docs/settings.md) | metric or imperial, the units setting, a unit in the phrase |
| [The Open-Meteo source](docs/openmeteo.md) | the request, the cache and the errors |
| [Run the tests](docs/testing.md) | unit tests, end-to-end tests with the frozen clock, the phrase check |

## License

[Apache-2.0](./LICENSE). Credits: OpenVoiceOS, Mycroft AI.
