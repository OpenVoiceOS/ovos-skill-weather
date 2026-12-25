# ovos-skill-weather documentation
<!-- agent-hint
covers: the reading order of the docs and one line for each page
source: docs/
generated: no
verify: python docs/check_examples.py
see: ../README.md
-->

The skill speaks the current weather and the forecast for your location or for a city that you name. The [README](../README.md) gives the install command.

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
