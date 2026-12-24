# Screens and sessions
<!-- agent-hint
covers: the GUI pages of each request, the session that gets them, the Mark 1 faceplate
source: __init__.py (the _display_* and _*_page methods, _report_current_weather, _report_one_day_forecast, _schedule_followup, stop)
generated: no
verify: diff <(grep -o 'show_page("[A-Za-z]*"' __init__.py | cut -d'"' -f2 | sort -u) <(grep '^|' docs/gui.md | grep -o '`[A-Z][A-Za-z]*`' | tr -d '`' | sort -u) && python -m pytest test/unittests/test_gui_any_session.py -q
see: testing.md
-->

The skill sends these GUI pages with the answer:

| Request | Page |
| :--- | :--- |
| current weather | `CurrentWeather`, then `HourlyForecast`, then `DailyForecast` |
| hourly forecast | `HourlyForecast` |
| one day | `SingleDay` |
| several days, the weekend, the week | `DailyForecast` |
| sunrise, sunset | `SunriseSunset` |

## The session selects the screen

Each GUI message carries the session of the request. ovos-gui uses the session to select the screen. A HiveMind satellite with a screen gets the page of its own request, and the page does not open on the local device. This needs the versions below.

The skill needs `ovos-bus-client>=2.12.4a1`. From that version, the release of a page reaches only the screen of its session.

The device that runs the GUI service needs `ovos-gui>=1.6.0a1`. Older versions, the stable 1.3.4 included, ignore the session. The page of a satellite then opens on the local screen.

## Later steps

The skill speaks and then returns. It does not wait for a screen. The event scheduler runs the later steps, with the context of the request:

- The current weather shows the hourly page after 7 seconds, and the daily page 7 seconds after that.
- The Mark 1 faceplate goes back to its idle state with the last page of the current weather. For a one-day forecast, this is 5 seconds after the speech.

A new weather request or a stop from the same session cancels the later steps of that session, and sets its faceplate back to idle.

The later steps end when the skill is unloaded. When this happens between two steps, a Mark 1 that runs as a satellite keeps the weather on its faceplate, and its mouth does not move with the speech. The next weather request or stop from that satellite corrects this.

## Mark 1 faceplate

The current weather and the one-day forecast also send the weather icon and the temperature to the faceplate. The message carries the context of the request, so a Mark 1 that runs as a satellite gets its own weather.

## Stop

A stop request removes the page from the screen of the session that sent it.

---
[← Prev](settings.md) · [Home](index.md) · [Next →](openmeteo.md)
