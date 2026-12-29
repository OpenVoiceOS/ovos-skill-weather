"""Words for an overcast or grey sky ask about clouds, in every locale that
lists them. The real handler runs, and the test compares the spoken text with
sentences written by hand."""
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from ovos_bus_client.message import Message
from ovos_bus_client.session import Session
from ovos_utils.messagebus import FakeBus
from ovos_skill_weather import WeatherSkill
from ovos_skill_weather.weather_helpers.weather import WeatherCondition

SKILL_ID = "ovos-skill-weather.openvoiceos"
CLEAR_SKY, OVERCAST = 0, 3

# lang: (questions, spoken answers under an overcast sky, spoken answers under a clear sky)
ROWS = {
    "ca-ES": (["el cel està encapotat", "el cel està tapat", "hi ha nuvolositat", "el cel està gris", "el cel està trist"],
              ["Sembla que avui serà cel cobert", "Sí, avui serà un dia cel cobert"],
              ["No, avui s'espera un dia cel clar",
               "No, les previsions meteorològiques per a avui indiquen un dia cel clar"]),
    "da-DK": (["er der noget skydække", "er det gråt udenfor", "er det dystert udenfor"],
              ["Det ser ud til, at der vil være overskyet i dag", "Ja, det bliver overskyet i dag"],
              ["Nej, prognosen siger klar himmel i dag", "Nej, klar himmel forventes i dag"]),
    "de-DE": (["ist es bedeckt", "ist es draußen düster", "ist es draußen grau", "gibt es eine Wolkendecke"],
              ["Es sieht so aus, als ob es heute Bewölkung geben wird", "Ja, es wird heute Bewölkung vorausgesagt"],
              ["Nein, es wird klarer Himmel für heute vorhergesagt", "Nein, für heute wird klarer Himmel erwartet"]),
    "es-CO": (["está el cielo apagado", "está el día gris", "está el cielo cubierto", "está el día triste",
               "está el día feo"],
              ["Parece que hoy habrá nublado", "Sí, va a haber nublado hoy"],
              ["No, el pronóstico dice cielo despejado hoy", "No, cielo despejado se espera para hoy"]),
    "es-ES": (["está el cielo apagado", "está el día gris", "está el cielo cubierto", "está el día triste",
               "está el día feo"],
              ["Parece que hoy habrá nublado", "Sí, va a haber nublado hoy"],
              ["No, el pronóstico dice cielo despejado hoy", "No, cielo despejado se espera para hoy"]),
    "gl-ES": (["está cuberto agora mesmo", "está o día gris", "está o día escuro"],
              ["Dan. Hoxe vai haber nubrado", "Para hoxe dan nubrado"],
              ["Non, a previsión é de ceo despexado para hoxe", "Non. Hoxe prevese ceo despexado"]),
    "nb-NO": (["er det noe skydekke", "er det grått ute", "er været trist"],
              ["Det ser ut til at det blir overskyet i dag", "Ja, det blir overskyet i dag"],
              ["Nei, værmeldingen sier klar himmel i dag", "Nei, det er meldt klar himmel i dag"]),
    "nl-NL": (["is er bewolking", "is het grijs buiten", "is het somber buiten"],
              ["Het lijkt erop dat er vandaag bewolkt zal zijn", "Ja, het wordt bewolkt vandaag."],
              ["Nee, de voorspelling is voor heldere hemel vandaag", "Nee, heldere hemel wordt vandaag verwacht"]),
    "oc-FR": (["lo cèl es cobèrt", "i a nivolositat", "lo cèl es gris", "lo cèl es trist"],
              ["Sembla que serà uèi cèl cobèrt", "Òc, serà uèi un jorn cèl cobèrt"],
              ["Pas, s'espèra uèi un jorn cèl clar",
               "Pas, las previsions meteorologicas per indican uèi un jorn cèl clar"]),
    "pt-BR": (["está encoberto", "está cinza lá fora", "está escuro lá fora"],
              ["Parece que haverá nublado hoje", "Sim, haverá nublado hoje"],
              ["Não, a previsão é de céu limpo hoje", "Não, céu limpo é esperado hoje"]),
}


class TestGreySkyIsCloudy(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.skill = WeatherSkill()
        cls.skill._startup(FakeBus(), SKILL_ID)

    def _answer(self, lang, question, weather_code):
        weather = SimpleNamespace(condition=WeatherCondition(weather_code))
        report = SimpleNamespace(get_weather_for_intent=lambda intent_data: weather)
        session = Session(f"{lang}-{question}-{weather_code}", lang=lang)
        message = Message("test", {"utterance": question, "lang": lang}, {"session": session.serialize()})
        with patch.object(self.skill, "_get_weather", return_value=report), \
                patch.object(self.skill, "speak") as speak:
            self.skill.handle_weather_condition(message)
        return speak.call_args.args[0]

    def test_overcast_sky_gets_yes_and_clear_sky_gets_no(self):
        for lang, (questions, yes, no) in ROWS.items():
            for question in questions:
                with self.subTest(lang=lang, question=question):
                    self.assertIn(self._answer(lang, question, OVERCAST), yes)
                    self.assertIn(self._answer(lang, question, CLEAR_SKY), no)


if __name__ == "__main__":
    unittest.main()
