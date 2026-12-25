# ovos-skill-weather

The OVOS skill that speaks the weather and the forecast from Open-Meteo.

## Map

| Path | Content |
| :--- | :--- |
| `__init__.py` | `WeatherSkill`: the intent handlers |
| `weather_helpers/` | the Open-Meteo request, the units, the dialog builders |
| `locale/<lang>/` | intents, dialogs and vocabularies |
| `test/unittests/`, `test/end2end/` | unit tests; bus tests with ovoscope |
| `docs/` | the pages, `verify_phrases.py` and `check_examples.py` |

The repository root is the package `ovos_skill_weather` (`pyproject.toml`).

## Setup and tests

```bash
uv venv -p 3.11
uv pip install --python .venv/bin/python --prerelease=allow -e '.[test]'
.venv/bin/python -m pytest test/unittests
.venv/bin/python -m pytest test/end2end
.venv/bin/python docs/check_examples.py
```

## Rules

- Open pull requests against `dev`, with conventional commit titles.
- The release workflow writes `version.py`. Do not edit it.
- Each phrase in `docs/usage.md` must start the intent of its section (`docs/verify_phrases.py`).
- Run `docs/check_examples.py` after a change to a spoken value, a unit, a setting or a page example.
