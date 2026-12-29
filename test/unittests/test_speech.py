import datetime
import unittest
from pathlib import Path

import ovos_skill_weather
from ovos_skill_weather.weather_helpers.speech import spoken_time


class TestSpokenTimePtPT(unittest.TestCase):
    def _say(self, hour, minute):
        return spoken_time(datetime.datetime(2026, 3, 4, hour, minute), "pt-PT")

    def test_minutes_past(self):
        self.assertEqual(self._say(7, 5), "sete e cinco")

    def test_minutes_to(self):
        self.assertEqual(self._say(18, 40), "sete menos vinte")

    def test_noon(self):
        self.assertEqual(self._say(12, 0), "meio-dia")

    def test_midnight(self):
        self.assertEqual(self._say(0, 0), "meia-noite")


class TestSpokenTimePtBR(unittest.TestCase):
    """Gold from chronologia test/test_spoken_pt_br.py (Cunha & Cintra 2017
    p. 385)."""

    def _say(self, hour, minute):
        return spoken_time(datetime.datetime(2026, 3, 4, hour, minute), "pt-BR")

    def test_half_past_noon(self):
        self.assertEqual(self._say(12, 30), "meio-dia e meio")

    def test_half_past_midnight(self):
        self.assertEqual(self._say(0, 30), "meia-noite e meia")

    def test_minutes_past_noon(self):
        self.assertEqual(self._say(12, 10), "meio-dia e dez")

    def test_whole_hour(self):
        self.assertEqual(self._say(7, 0), "sete em ponto")


class TestNoonAndMidnight(unittest.TestCase):
    LOCALES = [path.name for path in
               (Path(ovos_skill_weather.__file__).parent / "locale").iterdir() if path.is_dir()]

    @staticmethod
    def _say(lang, hour, minute=0):
        return spoken_time(datetime.datetime(2026, 3, 4, hour, minute), lang)

    def test_each_has_its_own_word(self):
        for lang, midnight, noon in (
                ("en-US", "midnight", "noon"),
                ("cs-CZ", "půlnoc", "poledne"),
                ("fi-FI", "keskiyö", "keskipäivä"),
                ("fr-FR", "minuit", "midi"),
                ("hu-HU", "éjfél", "dél"),
                ("it-IT", "mezzanotte", "mezzogiorno"),
                ("ru-RU", "полночь", "полдень"),
                ("tr-TR", "gece yarısı", "öğle"),
                ("de-DE", "Mitternacht", "zwölf Uhr mittags"),
                ("nl-NL", "middernacht", "twaalf uur 's middags")):
            with self.subTest(lang=lang):
                self.assertEqual((self._say(lang, 0), self._say(lang, 12)), (midnight, noon))

    def test_no_locale_says_noon_and_midnight_alike(self):
        self.assertEqual(len(self.LOCALES), 25)
        for lang in self.LOCALES:
            with self.subTest(lang=lang):
                self.assertNotEqual(self._say(lang, 0), self._say(lang, 12))

    def test_no_other_time_gets_a_part_of_the_day(self):
        self.assertEqual(self._say("en-US", 9), "nine o'clock")
        self.assertEqual(self._say("en-US", 21), "nine o'clock")
        self.assertEqual(self._say("en-US", 12, 30), "half past twelve")
        self.assertEqual(self._say("de-DE", 21), "neun Uhr")

    def test_polish_tells_the_morning_from_the_evening(self):
        self.assertEqual(self._say("pl-PL", 9), "dziewiąta rano")
        self.assertEqual(self._say("pl-PL", 21), "dziewiąta wieczorem")
        self.assertEqual(self._say("pl-PL", 0), "dwunasta w nocy")
        self.assertEqual(self._say("pl-PL", 12), "dwunasta w południe")


class TestSpokenTimeOtherLocales(unittest.TestCase):
    def test_en_us(self):
        dt = datetime.datetime(2026, 3, 4, 7, 5)
        self.assertEqual(spoken_time(dt, "en-US"), "five past seven")
