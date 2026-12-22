"""A yes or no question about the sky gets the answer that the forecast gives.

Each row sends one utterance through the m2v pipeline and the real handler,
with Open-Meteo stubbed to one WMO weather code (0 clear sky, 3 overcast,
95 thunderstorm). The test compares the spoken text with sentences written by
hand.
"""
import datetime
from unittest import mock

import pytest
import pytz
from ovos_bus_client.message import Message
from ovos_bus_client.session import Session
from ovoscope import CaptureSession, get_m2v_minicroft

SKILL_ID = "ovos-skill-weather.openvoiceos"
TZ = "Europe/Lisbon"
FROZEN = pytz.timezone(TZ).localize(datetime.datetime(2026, 3, 4, 14, 35))
HELPERS = "ovos_skill_weather.weather_helpers"
CLEAR, OVERCAST, STORM = 0, 3, 95

YES = {
    "en-US": ("It looks like there will be {} today", "Yes, it is going to be {} today"),
    "da-DK": ("Det ser ud til, at der vil være {} i dag", "Ja, det bliver {} i dag"),
    "nb-NO": ("Det ser ut til at det blir {} i dag", "Ja, det blir {} i dag"),
    "pt-PT": ("Parece que hoje vai haver {}", "Sim, hoje vai ser {}"),
}
NO = {
    "en-US": ("No, the forecast calls for {} today", "No, {} is expected today"),
    "da-DK": ("Nej, prognosen siger {} i dag", "Nej, {} forventes i dag"),
    "nb-NO": ("Nei, værmeldingen sier {} i dag", "Nei, det er meldt {} i dag"),
    "pt-PT": ("Não, a previsão aponta para {} hoje", "Não, o {} é esperado hoje"),
}

# (lang, utterance, weather code, answer, spoken condition)
ROWS = [
    ("en-US", "is the sky clear", CLEAR, YES, "clear sky"),
    ("en-US", "is the sky clear", OVERCAST, NO, "overcast"),
    ("en-US", "is it stormy", STORM, YES, "thunderstorm"),
    ("da-DK", "er himlen klar", CLEAR, YES, "klar himmel"),
    ("da-DK", "er himlen klar", OVERCAST, NO, "overskyet"),
    ("da-DK", "er det gråt udenfor", OVERCAST, YES, "overskyet"),
    ("da-DK", "er det gråt udenfor", CLEAR, NO, "klar himmel"),
    ("da-DK", "er det dystert udenfor", OVERCAST, YES, "overskyet"),
    ("nb-NO", "er det grått ute", OVERCAST, YES, "overskyet"),
    ("nb-NO", "er det grått ute", CLEAR, NO, "klar himmel"),
    ("pt-PT", "há céu limpo", CLEAR, YES, "céu limpo"),
    ("pt-PT", "há céu limpo", OVERCAST, NO, "nublado"),
]


def _report(code):
    first = FROZEN.replace(tzinfo=None, hour=0, minute=0)
    hours = [(first + datetime.timedelta(hours=h)).isoformat(timespec="minutes") for h in range(7 * 24)]
    days = [(first.date() + datetime.timedelta(days=d)).isoformat() for d in range(7)]
    n = len(hours)
    return {
        "timezone": TZ, "current_weather": {"time": "2026-03-04T14:00"},
        "hourly": {
            "time": hours, "temperature_2m": [14.0] * n, "apparent_temperature": [13.0] * n,
            "relativehumidity_2m": [60] * n, "pressure_msl": [1015.0] * n, "windspeed_10m": [10.0] * n,
            "winddirection_10m": [270] * n, "weathercode": [code] * n, "shortwave_radiation": [100.0] * n,
            "precipitation": [0.0] * n, "precipitation_probability": [0] * n, "is_day": [1] * n},
        "daily": {
            "time": days, "sunrise": [f"{d}T07:05" for d in days], "sunset": [f"{d}T18:40" for d in days],
            "temperature_2m_max": [18.0] * 7, "temperature_2m_min": [9.0] * 7, "weathercode": [code] * 7,
            "uv_index_max": [3.0] * 7, "precipitation_sum": [0.0] * 7,
            "precipitation_probability_max": [0] * 7, "windspeed_10m_max": [12.0] * 7,
            "winddirection_10m_dominant": [270] * 7},
        "hourly_units": {"temperature_2m": "°C", "windspeed_10m": "km/h"},
        "daily_units": {"temperature_2m_max": "°C", "windspeed_10m_max": "km/h"}}


@pytest.fixture(scope="module")
def ask():
    """Return ask(lang, utterance, code), which gives the spoken sentences."""
    response = mock.Mock()
    booted = {}

    def now(tz=None):
        return FROZEN.astimezone(tz or FROZEN.tzinfo)

    def _ask(lang, utterance, code):
        if lang not in booted:
            for minicroft in booted.values():
                minicroft.stop()
            booted.clear()
            booted[lang] = get_m2v_minicroft([SKILL_ID], lang=lang)
            booted[lang].intents.pipeline_plugins["ovos-m2v-pipeline"]._ensure_model(background_ok=False)
        response.json.side_effect = lambda: _report(code)
        session = Session(f"{lang}-{utterance}-{code}", time_format="half", system_unit="metric",
                          location={"lat": 38.7223, "lon": -9.1393, "tz": TZ})
        session.lang = lang
        capture = CaptureSession(booted[lang])
        capture.capture(Message("recognizer_loop:utterance", {"utterances": [utterance], "lang": lang},
                                {"session": session.serialize(), "source": "A", "destination": "B"}),
                        timeout=30)
        return [m.data["utterance"] for m in capture.finish()
                if m.msg_type in ("speak", "ovos.utterance.speak")]

    with mock.patch(f"{HELPERS}.openmeteo.requests.get", return_value=response), \
            mock.patch(f"{HELPERS}.intent.now_local", now), \
            mock.patch(f"{HELPERS}.util.now_local", now), \
            mock.patch(f"{HELPERS}.dialog.now_local", now), \
            mock.patch(f"{HELPERS}.weather.convert_to_local_datetime",
                       lambda iso, tz: pytz.timezone(tz).localize(datetime.datetime.fromisoformat(iso))):
        yield _ask
        for minicroft in booted.values():
            minicroft.stop()


@pytest.mark.parametrize("lang,utterance,code,answer,condition", ROWS,
                         ids=[f"{r[0]}-{r[1]}-{r[2]}" for r in ROWS])
def test_answer_follows_the_forecast(ask, lang, utterance, code, answer, condition):
    spoken = ask(lang, utterance, code)
    assert spoken, f"nothing spoken for {utterance!r}"
    assert spoken[0] in [sentence.format(condition) for sentence in answer[lang]]
