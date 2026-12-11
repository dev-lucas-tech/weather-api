from datetime import datetime
from enum import StrEnum

from pydantic import BaseModel

from app.conditions import Language, describe


class Reading(BaseModel):
    """A weather measurement as returned by the provider."""

    city_id: int
    city: str
    country: str
    temperature_c: float
    feels_like_c: float
    humidity_pct: int
    pressure_hpa: int
    wind_speed_ms: float
    condition_code: int
    description: str
    observed_at: datetime


class StoredReading(Reading):
    """A measurement already saved in the database."""

    id: int
    collected_at: datetime


class Units(StrEnum):
    METRIC = "metric"
    IMPERIAL = "imperial"


MPH_PER_MS = 2.236936


def _format(value: float, unit: str) -> str:
    return f"{round(value, 2) + 0.0:g} {unit}"  # + 0.0 turns -0.0 into 0


class WeatherResponse(BaseModel):
    """A stored reading as shown to the user, with the unit next to each value."""

    id: int
    city_id: int
    city: str
    country: str
    temperature: str
    feels_like: str
    humidity: str
    pressure: str
    wind_speed: str
    description: str
    observed_at: datetime
    collected_at: datetime

    @classmethod
    def from_reading(
        cls, reading: StoredReading, units: Units, language: Language = Language.PT_BR
    ) -> "WeatherResponse":
        temperature, feels_like = reading.temperature_c, reading.feels_like_c
        wind_speed, degrees, speed = reading.wind_speed_ms, "°C", "m/s"
        if units is Units.IMPERIAL:
            temperature = temperature * 9 / 5 + 32
            feels_like = feels_like * 9 / 5 + 32
            wind_speed, degrees, speed = wind_speed * MPH_PER_MS, "°F", "mph"
        return cls(
            **reading.model_dump(include={
                "id", "city_id", "city", "country", "observed_at", "collected_at",
            }),
            description=describe(reading.condition_code, language, reading.description),
            temperature=_format(temperature, degrees),
            feels_like=_format(feels_like, degrees),
            humidity=f"{reading.humidity_pct}%",
            pressure=f"{reading.pressure_hpa} hPa",
            wind_speed=_format(wind_speed, speed),
        )
