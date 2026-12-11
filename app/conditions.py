"""Weather condition texts by OpenWeather code: https://openweathermap.org/weather-conditions"""

from enum import StrEnum


class Language(StrEnum):
    PT_BR = "pt-br"
    EN_US = "en-us"


# code: (pt-br, en-us)
_CONDITIONS = {
    200: ("trovoada com chuva fraca", "thunderstorm with light rain"),
    201: ("trovoada com chuva", "thunderstorm with rain"),
    202: ("trovoada com chuva forte", "thunderstorm with heavy rain"),
    210: ("trovoada fraca", "light thunderstorm"),
    211: ("trovoada", "thunderstorm"),
    212: ("trovoada forte", "heavy thunderstorm"),
    221: ("trovoadas isoladas", "ragged thunderstorm"),
    230: ("trovoada com garoa fraca", "thunderstorm with light drizzle"),
    231: ("trovoada com garoa", "thunderstorm with drizzle"),
    232: ("trovoada com garoa forte", "thunderstorm with heavy drizzle"),
    300: ("garoa fraca", "light drizzle"),
    301: ("garoa", "drizzle"),
    302: ("garoa forte", "heavy drizzle"),
    310: ("chuvisco fraco", "light drizzle rain"),
    311: ("chuvisco", "drizzle rain"),
    312: ("chuvisco forte", "heavy drizzle rain"),
    313: ("pancadas de chuva e garoa", "shower rain and drizzle"),
    314: ("pancadas fortes de chuva e garoa", "heavy shower rain and drizzle"),
    321: ("pancadas de garoa", "shower drizzle"),
    500: ("chuva leve", "light rain"),
    501: ("chuva moderada", "moderate rain"),
    502: ("chuva forte", "heavy rain"),
    503: ("chuva muito forte", "very heavy rain"),
    504: ("chuva extrema", "extreme rain"),
    511: ("chuva congelante", "freezing rain"),
    520: ("pancadas de chuva fraca", "light shower rain"),
    521: ("pancadas de chuva", "shower rain"),
    522: ("pancadas de chuva forte", "heavy shower rain"),
    531: ("pancadas de chuva isoladas", "ragged shower rain"),
    600: ("neve fraca", "light snow"),
    601: ("neve", "snow"),
    602: ("neve forte", "heavy snow"),
    611: ("chuva com neve", "sleet"),
    612: ("pancadas fracas de chuva com neve", "light shower sleet"),
    613: ("pancadas de chuva com neve", "shower sleet"),
    615: ("chuva fraca e neve", "light rain and snow"),
    616: ("chuva e neve", "rain and snow"),
    620: ("pancadas de neve fraca", "light shower snow"),
    621: ("pancadas de neve", "shower snow"),
    622: ("pancadas de neve forte", "heavy shower snow"),
    701: ("névoa", "mist"),
    711: ("fumaça", "smoke"),
    721: ("névoa seca", "haze"),
    731: ("redemoinhos de poeira ou areia", "sand and dust whirls"),
    741: ("nevoeiro", "fog"),
    751: ("areia", "sand"),
    761: ("poeira", "dust"),
    762: ("cinzas vulcânicas", "volcanic ash"),
    771: ("rajadas de vento", "squalls"),
    781: ("tornado", "tornado"),
    800: ("céu limpo", "clear sky"),
    801: ("poucas nuvens", "few clouds"),
    802: ("nuvens dispersas", "scattered clouds"),
    803: ("nublado", "broken clouds"),
    804: ("nublado", "overcast clouds"),
}

DESCRIPTIONS = {
    Language.PT_BR: {code: texts[0] for code, texts in _CONDITIONS.items()},
    Language.EN_US: {code: texts[1] for code, texts in _CONDITIONS.items()},
}


def describe(code: int, language: Language, fallback: str) -> str:
    """Translated text of a condition, or the provider's own text for a code we do not know."""
    return DESCRIPTIONS[language].get(code, fallback)
