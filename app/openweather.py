from datetime import datetime, timezone

import httpx

from app.errors import CityNotFound, UpstreamError, UpstreamRateLimited, UpstreamTimeout
from app.schemas import Reading

URL = "https://api.openweathermap.org/data/2.5/weather"
TIMEOUT_SECONDS = 5
ERRORS_BY_STATUS = {404: CityNotFound, 429: UpstreamRateLimited}


class OpenWeatherClient:
    def __init__(self, http: httpx.Client, api_key: str):
        self._http = http
        self._api_key = api_key

    def fetch(self, city: str, country: str | None) -> Reading:
        params = {
            "q": f"{city},{country}" if country else city,
            "appid": self._api_key,
            "units": "metric",
            "lang": "pt_br",
        }
        # "from None" keeps the URL, which carries the API key, out of tracebacks.
        try:
            response = self._http.get(URL, params=params, timeout=TIMEOUT_SECONDS)
        except httpx.TimeoutException:
            raise UpstreamTimeout from None
        except httpx.HTTPError:
            raise UpstreamError from None

        if response.status_code != 200:
            raise ERRORS_BY_STATUS.get(response.status_code, UpstreamError)
        return self._parse(response)

    @staticmethod
    def _parse(response: httpx.Response) -> Reading:
        try:
            data = response.json()
            return Reading(
                city_id=data["id"],
                city=data["name"],
                country=data["sys"]["country"],
                temperature_c=data["main"]["temp"],
                feels_like_c=data["main"]["feels_like"],
                humidity_pct=data["main"]["humidity"],
                pressure_hpa=data["main"]["pressure"],
                wind_speed_ms=data["wind"]["speed"],
                condition_code=data["weather"][0]["id"],
                description=data["weather"][0]["description"],
                observed_at=datetime.fromtimestamp(data["dt"], tz=timezone.utc),
            )
        except (ValueError, KeyError, IndexError, TypeError):
            raise UpstreamError from None
