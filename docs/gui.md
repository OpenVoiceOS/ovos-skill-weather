# Screens and sessions
<!-- agent-hint
covers: the GUI pages of each request, the session that gets them, what stays on the local device
source: __init__.py (the _display_* methods, _report_current_weather, _report_one_day_forecast, stop)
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

The pages of the current weather follow each other. The skill waits 7 seconds before the second and the third page, while it speaks the answer. It sends them to every session.

The device that runs the GUI service needs `ovos-gui>=1.6.0a1`. Older versions, the stable 1.3.4 included, ignore the session. The page of a satellite then opens on the local screen.

## What only the local device does

The local device has the session `default`. Only this session has the Mark 1 faceplate, which shows the weather icon and the temperature for a few seconds. For a one-day forecast, the faceplate step needs a connected GUI, because it waits before the speech.

## Stop

A stop request removes the page from the screen of the session that sent it.

---
[← Prev](settings.md) · [Home](index.md) · [Next →](openmeteo.md)
