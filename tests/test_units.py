import pytest

from app.schemas import StoredReading, Units, WeatherResponse
from tests.fakes import OBSERVED_AT, make_reading


def convert(units, **values):
    reading = StoredReading(id=1, collected_at=OBSERVED_AT, **make_reading(**values).model_dump())
    return WeatherResponse.from_reading(reading, units)


@pytest.mark.parametrize(
    ("celsius", "fahrenheit"),
    [(0, "32 °F"), (100, "212 °F"), (-40, "-40 °F"), (37, "98.6 °F"), (-3.94, "24.91 °F"),
     (-17.78, "0 °F")],
)
def test_converts_temperature_to_fahrenheit(celsius, fahrenheit):
    response = convert(Units.IMPERIAL, temperature_c=celsius, feels_like_c=celsius)

    assert (response.temperature, response.feels_like) == (fahrenheit, fahrenheit)


@pytest.mark.parametrize(("ms", "mph"), [(0, "0 mph"), (1, "2.24 mph"), (10, "22.37 mph"), (113, "252.77 mph")])
def test_converts_wind_speed_to_miles_per_hour(ms, mph):
    assert convert(Units.IMPERIAL, wind_speed_ms=ms).wind_speed == mph


@pytest.mark.parametrize(("celsius", "text"), [(0, "0 °C"), (-5.5, "-5.5 °C"), (22.86, "22.86 °C"), (30.0, "30 °C")])
def test_metric_keeps_the_stored_value(celsius, text):
    assert convert(Units.METRIC, temperature_c=celsius).temperature == text
