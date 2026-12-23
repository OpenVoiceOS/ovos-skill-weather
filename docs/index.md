# ovos-skill-weather documentation
<!-- agent-hint
covers: the reading order of the docs and one line for each page
source: docs/
generated: no
verify: diff <(ls docs/*.md | grep -v index.md | xargs -n1 basename | sort) <(grep -o '([a-z0-9-]*\.md)' docs/index.md | tr -d '()' | sort -u)
see: ../README.md
-->

The skill speaks the current weather and the forecast for your location or for a city that you name.

## Quickstart

```bash
uv pip install --prerelease=allow ovos-skill-weather
```

Say "when is the sunset". The skill answers with one of three sentences, for example:

```text
the sun will set at <time> today
```

The forecast fills `<time>`. After the sunset, the skill uses `current_sunset_past_local.dialog` instead, for example "the sun set at <time> today".

## Pages

| Page | What you get there |
| :--- | :--- |
| [Phrases for each intent](usage.md) | the example phrases for each of the eight intents |
| [How the skill speaks the day](days.md) | when the skill says "today" and when it says the weekday |
| [Units and settings](settings.md) | how the skill selects metric or imperial units |
| [Screens and sessions](gui.md) | the GUI page of each request, and which screen shows it |
| [The Open-Meteo source](openmeteo.md) | what the skill asks Open-Meteo for, and what it says on an error |
| [Run the tests](testing.md) | the unit tests, the end-to-end tests with the frozen clock, and the phrase check |

## Libraries

| Library | Use in the skill |
| :--- | :--- |
| [ovos-workshop](https://github.com/OpenVoiceOS/ovos-workshop) | the skill framework |
| [chronologia](https://github.com/TigreGotico/chronologia) | reads the day, the part of the day and the number of days of a request |
| [numtag](https://github.com/TigreGotico/numtag) | finds the number of days in a multi-day request |
| [ovos-date-parser](https://github.com/OpenVoiceOS/ovos-date-parser) | speaks the dates and times in the answers |
| [ovos-utterance-normalizer](https://github.com/OpenVoiceOS/ovos-utterance-normalizer) | normalizes the utterance before intent matching |
