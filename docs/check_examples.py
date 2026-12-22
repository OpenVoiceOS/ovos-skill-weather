"""Run the examples of the README and the docs. Exit 1 when one differs.

Run it with the Python of an environment that has the skill and padacioso
installed. The clock is frozen at Wednesday 2026-03-04 Europe/Lisbon, and the
network is replaced by fixed Open-Meteo and OpenStreetMap answers.
"""
import datetime
import os
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from unittest import mock

HOME = tempfile.mkdtemp()
for key in ("XDG_CONFIG_HOME", "XDG_DATA_HOME", "XDG_CACHE_HOME", "XDG_STATE_HOME"):
    os.environ[key] = HOME

import pytz
from ovos_bus_client.message import Message
from ovos_bus_client.session import Session
from ovos_utils.fakebus import FakeBus
from ovos_utils.log import LOG
import ovos_skill_weather

ROOT = Path(__file__).resolve().parent.parent
HELPERS = "ovos_skill_weather.weather_helpers"
SKILL_ID = "ovos-skill-weather.openvoiceos"
TZ = "Europe/Lisbon"
ZONE = pytz.timezone(TZ)
CLOCK = [None]
LOCATION = {"coordinate": {"latitude": 38.72, "longitude": -9.14},
            "timezone": {"code": TZ},
            "city": {"name": "Lisbon",
                     "state": {"name": "Lisbon", "country": {"name": "Portugal"}}}}

# command in a bash block -> why this script does not run it
NOT_RUN = {
    "uv pip install --prerelease=allow ovos-skill-weather": "network",
    "uv venv && uv pip install --python .venv/bin/python --prerelease=allow -e '.[test]'": "network",
    ".venv/bin/python -m pytest test/unittests": "the test suite runs in CI",
    ".venv/bin/python -m pytest test/end2end": "model download",
    ".venv/bin/python -m pytest test/end2end/test_spoken_day_name.py -q": "model download",
}
# commands that this script is or runs
RUN = {"python docs/check_examples.py", "python docs/verify_phrases.py"}


def at(hour, minute):
    CLOCK[0] = ZONE.localize(datetime.datetime(2026, 3, 4, hour, minute))


def now(tz=None):
    return CLOCK[0].astimezone(tz or ZONE)


def report():
    start = datetime.datetime(2026, 3, 4)
    hours = [(start + datetime.timedelta(hours=h)).isoformat(timespec="minutes") for h in range(168)]
    days = [(start + datetime.timedelta(days=d)).date().isoformat() for d in range(7)]
    hourly = {name: [value] * 168 for name, value in (
        ("temperature_2m", 15.0), ("relativehumidity_2m", 70), ("windspeed_10m", 10.0),
        ("winddirection_10m", 270), ("weathercode", 1), ("precipitation", 0.0),
        ("precipitation_probability", 0), ("shortwave_radiation", 100.0), ("is_day", 1))}
    daily = {name: [value] * 7 for name, value in (
        ("temperature_2m_max", 18.0), ("temperature_2m_min", 9.0), ("weathercode", 1),
        ("uv_index_max", 3.0), ("precipitation_sum", 0.0), ("precipitation_probability_max", 0),
        ("windspeed_10m_max", 12.0), ("winddirection_10m_dominant", 270))}
    daily.update(time=days, sunrise=[d + "T07:05" for d in days], sunset=[d + "T18:40" for d in days])
    units = {"temperature_2m": "C", "temperature_2m_max": "C", "windspeed_10m": "ms", "windspeed_10m_max": "ms"}
    return {"timezone": TZ, "current_weather": {"time": "2026-03-04T14:00", "temperature": 15.0,
                                                 "windspeed": 10.0, "winddirection": 270, "weathercode": 1},
            "hourly": {"time": hours, **hourly}, "daily": daily, "hourly_units": units, "daily_units": units}


REQUESTS = []
OPEN_METEO = {"status": 200}


def get(url, params=None, **kwargs):
    response = mock.Mock(status_code=200)
    if "open-meteo" in url:
        REQUESTS.append(params)
        response.status_code = OPEN_METEO["status"]
        response.json.side_effect = report if response.status_code == 200 else (lambda: {"error": True})
    elif "search" in url:
        response.json.return_value = [] if params["q"] == "xyzzy" else [{"lat": "29.76", "lon": "-95.36"}]
    else:
        response.json.return_value = {"display_name": "Houston", "lat": "29.76", "lon": "-95.36",
                                      "address": {"city": "Houston", "state": "Texas",
                                                  "country": "United States", "country_code": "us"}}
    return response


at(14, 35)
for target, replacement in (
        ("requests.get", get), (f"{HELPERS}.intent.now_local", now), (f"{HELPERS}.util.now_local", now),
        (f"{HELPERS}.dialog.now_local", now),
        (f"{HELPERS}.weather.convert_to_local_datetime",
         lambda iso, tz: pytz.timezone(tz).localize(datetime.datetime.fromisoformat(iso)))):
    mock.patch(target, replacement).start()
LOG.set_level("CRITICAL")
bus = FakeBus()
spoken = []
bus.on("speak", spoken.append)
skill = ovos_skill_weather.WeatherSkill(bus=bus, skill_id=SKILL_ID)


def ask(intent, sentence, slots=None, **session):
    spoken.clear()
    REQUESTS.clear()
    session = Session("docs", lang="en-US", location=LOCATION,
                      **{"time_format": "half", "system_unit": "metric", **session})
    bus.emit(Message(f"{SKILL_ID}:{intent}.intent", {"utterance": sentence, "lang": "en-US", **(slots or {})},
                     {"session": session.serialize()}))
    for _ in range(1200):
        if spoken:
            meta = spoken[0].data.get("meta", {})
            return meta.get("dialog"), meta.get("data") or {}, spoken[0].data["utterance"]
        time.sleep(0.1)
    sys.exit(f"no answer: {sentence}")


def page(name):
    return (ROOT / name).read_text(encoding="utf-8")


checked, failed = 0, []


def check(where, what, expected, got):
    global checked
    checked += 1
    if expected != got:
        failed.append(f"{where}: {what}: the page says {expected!r}, the run gives {got!r}")


pages = ["README.md"] + [f"docs/{p.name}" for p in sorted((ROOT / "docs").glob("*.md"))]

# commands and links
for name in pages:
    for block in re.findall(r"^```bash\n(.*?)^```", page(name), re.M | re.S):
        for command in block.strip().splitlines():
            check(name, f"command is listed: {command}", True, command in RUN or command in NOT_RUN)
names = sorted(Path(p).name for p in pages[1:] if not p.endswith("index.md"))
check("README.md", "pages in the table", names, sorted(re.findall(r"\(docs/([a-z]+\.md)\)", page("README.md"))))
check("docs/index.md", "pages in the table", names, sorted(re.findall(r"\(([a-z]+\.md)\) \|", page("docs/index.md"))))

# spoken values
INTENTS = {"when is the sunset": "sunset", "when is sunrise today": "sunrise",
           "when is sunrise tomorrow": "sunrise", "what's the forecast for friday": "weather"}
for name in ("README.md", "docs/days.md"):
    rows = re.findall(r'^"(.+?)"\s+-> (\w+) = (.+)$', page(name), re.M)
    check(name, "has example rows", True, bool(rows))
    for sentence, slot, value in rows:
        check(name, sentence, value, ask(INTENTS[sentence], sentence)[1].get(slot))

at(21, 0)
check("README.md", "dialog of the sunset after the sunset", "daily_sunset_local",
      ask("sunset", "when is the sunset")[0])
at(14, 35)

lines = (ROOT / "locale/en-US/dialog/daily/daily_sunrise_local.dialog").read_text().split("\n")
block = re.search(r"these lines:\n\n```text\n(.*?)\n```", page("docs/days.md"), re.S)
check("docs/days.md", "daily_sunrise_local lines", block[1].split("\n"), [line for line in lines if line])

# units
UNITS = {"celsius": ("meter per second", "millimeter"), "fahrenheit": ("miles per hour", "inch")}
SENT = {"ms": "meter per second", "mph": "miles per hour", "mm": "millimeter", "inch": "inch"}
rows = re.findall(r"^\| `(metric|imperial)` \| (\w+) \| ([\w ]+) \| (\w+) \|$", page("docs/settings.md"), re.M)
check("docs/settings.md", "scale rows", 2, len(rows))
for scale, temperature, wind, rain in rows:
    ask("weather", "what is the weather", system_unit=scale)
    sent = REQUESTS[0]
    check("docs/settings.md", f"units of {scale}", (temperature, wind, rain),
          (sent["temperature_unit"], SENT[sent["windspeed_unit"]], SENT[sent["precipitation_unit"]]))
rows = re.findall(r"^\| `(default|celsius|fahrenheit)` \| (\w+) \| (\w+) \|$", page("docs/settings.md"), re.M)
check("docs/settings.md", "setting rows", 3, len(rows))
for setting, metric, imperial in rows:
    skill.settings["units"] = setting
    for scale, expected in (("metric", metric), ("imperial", imperial)):
        ask("weather", "what is the weather", system_unit=scale)
        check("docs/settings.md", f"units={setting}, session {scale}", expected, REQUESTS[0]["temperature_unit"])
skill.settings["units"] = "default"
for word, scale, expected in (("fahrenheit", "metric", "fahrenheit"), ("celsius", "imperial", "fahrenheit")):
    ask("weather", f"what is the weather in {word}", {"unit": word}, system_unit=scale)
    check("docs/settings.md", f"the word {word} in a {scale} session", expected, REQUESTS[0]["temperature_unit"])

# clock
rows = re.findall(r"^\| `(full|half)` \| ([a-z ]+) \|$", page("docs/settings.md"), re.M)
check("docs/settings.md", "clock rows", 2, len(rows))
for time_format, value in rows:
    check("docs/settings.md", f"sunset with {time_format}", value,
          ask("sunset", "when is the sunset", time_format=time_format)[1].get("time"))

# places
dialog = ask("weather", "what is the weather in houston", {"location": "houston"})[0]
check("docs/settings.md", "latitude of a named place", "current_weather_location 38.72",
      f"{dialog} {REQUESTS[0]['latitude']}")
text = ask("weather", "what is the weather in xyzzy", {"location": "xyzzy"})[2]
for name in ("docs/settings.md", "docs/openmeteo.md"):
    check(name, "answer for an unknown place", True, f'"{text}"' in page(name))

# request, cache and errors
ask("weather", "what is the weather")
first = dict(REQUESTS[0])
ask("weather", "what is the weather")
check("docs/openmeteo.md", "requests for the same question again", 1, len(REQUESTS))
table = page("docs/openmeteo.md").split("## The cache")[0]
for row in re.findall(r"^\| (`.+?) \| .+ \|$", table, re.M):
    for parameter in re.findall(r"`(\w+)`", row):
        check("docs/openmeteo.md", f"parameter {parameter}", True, parameter in first)
OPEN_METEO["status"] = 401
check("docs/openmeteo.md", "dialog on HTTP 401", "cant_get_forecast", ask("weather", "what is the weather")[0])

phrases = subprocess.run([sys.executable, "docs/verify_phrases.py"], cwd=ROOT, capture_output=True, text=True)
check("docs/usage.md", "phrases start their intent", 0, phrases.returncode)

print(f"{checked} checks, {len(failed)} failed")
print("Not run: a live forecast, the intent pipeline, audio, a GUI")
for command, reason in NOT_RUN.items():
    print(f"Not run ({reason}): {command}")
for failure in failed:
    print(failure)
sys.exit(1 if failed else 0)
