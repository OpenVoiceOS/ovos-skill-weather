# How the skill speaks the day
<!-- agent-hint
covers: the day word in daily answers: today, the weekday, the letter case
source: weather_helpers/util.py (get_speakable_day_of_week), weather_helpers/dialog.py
generated: no
verify: python docs/check_examples.py
see: testing.md
-->

A daily answer has a `{day}` slot. With the clock at Wednesday 4 March 2026, the en-US skill fills it like this:

```text
"when is sunrise today" -> day = today
"when is sunrise tomorrow" -> day = Thursday
"what's the forecast for friday" -> day = Friday
```

`test/end2end/test_spoken_day_name.py` checks the day word in other locales too.

## The rule

`get_speakable_day_of_week` in `weather_helpers/util.py` selects the word:

1. When the forecast day is today, or the day before today, the skill uses the relative word from `chronologia.spoken.spoken_date` ("today").
2. For every other day, the skill uses the weekday from `spoken_date`. A forecast for tomorrow says the weekday, not "tomorrow".
3. The weekday has the letter case of the language: "Thursday" in en-US, "Donnerstag" in de-DE, "jeudi" in fr-FR. The ru-RU dialogs have no preposition before the day, so ru-RU gives it with the weekday: "в четверг".

## Clock times

`chronologia.spoken` writes each time that the skill says. On the 12-hour clock, 12:00 and 00:00 are "noon" and "midnight", or "twelve" with its part of the day, as the language writes it ("zwölf Uhr mittags"). The sunrise and sunset dialogs keep "twelve o'clock", because their words before the time fit a number only: fi-FI "klo {time}", hu-HU "{time}-kor". Polish says the part of the day at each hour.

## On a screen

`chronologia.written` writes each date and clock time that a GUI shows. The clock is the 12-hour or 24-hour clock of the session.

- The multi-day screen shows the abbreviated weekday: "Thu", de-DE "Do".
- The hourly screen shows the hour: "6 PM" or "18:00", cs-CZ "6 odp.".
- The other screens show the abbreviated date in the order of the session: "Wed, Mar 4" or "Wed, 4 Mar". A language with one order only keeps it. oc-FR has no written date with names, so it shows the ISO date.

## Where the day goes

The dialog files put `{day}` before or after the rest of the sentence. For example, `locale/en-US/dialog/daily/daily_sunrise_local.dialog` has these lines:

```text
sunrise will be at {time} {day}
the sun will rise at {time} {day}
{day} the sun will rise at {time}
```

The skill selects one line at random for each answer.

---
[← Prev](usage.md) · [Home](index.md) · [Next →](settings.md)
