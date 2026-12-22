# Screens and sessions
<!-- agent-hint
covers: the GUI page of each request, what a satellite gets, what stays on the local device
source: __init__.py (the _display_* methods, _report_current_weather, _report_one_day_forecast, stop)
generated: no
verify: diff <(grep -o 'show_page("[A-Za-z]*"' __init__.py | cut -d'"' -f2 | sort -u) <(grep '^|' docs/gui.md | grep -o '`[A-Z][A-Za-z]*`' | tr -d '`' | sort -u) && python -m pytest test/unittests/test_gui_any_session.py -q
see: testing.md
-->

The skill sends one GUI page with the answer to these requests:

| Request | Page |
| :--- | :--- |
| current weather | `CurrentWeather` |
| hourly forecast | `HourlyForecast` |
| one day | `SingleDay` |
| several days, the weekend, the week | `DailyForecast` |
| sunrise, sunset | `SunriseSunset` |

## The session selects the screen

Each GUI message carries the session of the request. ovos-gui uses the session to select the screen. A HiveMind satellite with a screen gets the page of its own request, and the page does not open on the local device. This needs the versions below.

`ovos-bus-client` 2.11.30a1 is the first version that keeps the session on GUI messages.

The device that runs the GUI service needs `ovos-gui>=1.6.0a1`. Older versions, the stable 1.3.4 included, ignore the session. The page of a satellite then opens on the local screen.

## What only the local device does

The local device has the session `default`. Only this session has these steps:

- The Mark 1 faceplate shows the weather icon and the temperature for a few seconds.
- After the current weather, a device with a GUI shows the hourly page and then the daily page. The skill waits 7 seconds before each one.
- The skill sends the one-day page only when a GUI is connected. For a satellite, the skill always sends this page, because it cannot see the screen of the satellite.

## Stop

A stop request removes the page from the screen of the session that sent it.

---
[← Prev](settings.md) · [Home](index.md) · [Next →](openmeteo.md)
