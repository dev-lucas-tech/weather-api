import pytest
from fastapi.testclient import TestClient

from app.errors import (
    CityNotFound, DatabaseUnavailable, UpstreamError, UpstreamRateLimited, UpstreamTimeout,
)
from app.main import create_app
from app.service import WeatherService
from tests.fakes import FakeClient, FakeRepository, make_reading

TOKEN = "test-token-0123456789"
AUTH = {"X-API-Key": TOKEN}


def build(error=None):
    repository = FakeRepository()
    service = WeatherService(FakeClient(error), repository, 600)
    app = create_app(api_token=TOKEN, service=service, repository=repository)
    return TestClient(app), repository


@pytest.mark.parametrize("headers", [{}, {"X-API-Key": "wrong"}, {"X-API-Key": "ç".encode("latin-1")}])
@pytest.mark.parametrize(("method", "path"), [("get", "/weather/current?city=x"), ("get", "/weather/history")])
def test_weather_routes_require_token(method, path, headers):
    client, _ = build()

    assert client.request(method, path, headers=headers).status_code == 401


def test_current_returns_the_reading_and_stores_it_once():
    client, repository = build()

    first = client.get("/weather/current?city=Curitiba&country=BR", headers=AUTH)
    second = client.get("/weather/current?city=Curitiba&country=BR", headers=AUTH)

    assert (first.status_code, second.status_code) == (200, 200)
    assert first.json()["city"] == "Curitiba"
    assert len(repository.rows) == 1


def test_lists_stored_readings_filtered_by_city():
    client, _ = build()
    client.get("/weather/current?city=Curitiba", headers=AUTH)

    assert len(client.get("/weather/history?city=curitiba", headers=AUTH).json()) == 1
    assert client.get("/weather/history?city=Recife", headers=AUTH).json() == []


@pytest.mark.parametrize(
    "query",
    ["", "?city=", "?city=%20%20", "?city=a%00b", "?city=" + "a" * 101, "?city=x&country=BRA"],
)
def test_current_rejects_invalid_input(query):
    client, _ = build()

    assert client.get(f"/weather/current{query}", headers=AUTH).status_code == 422


@pytest.mark.parametrize("query", ["?limit=0", "?limit=101", "?offset=-1", "?offset=99999999999999999999"])
def test_list_rejects_invalid_pagination(query):
    client, _ = build()

    assert client.get(f"/weather/history{query}", headers=AUTH).status_code == 422


@pytest.mark.parametrize(
    ("error", "status"),
    [
        (CityNotFound(), 404), (UpstreamError(), 502), (UpstreamTimeout(), 504),
        (UpstreamRateLimited(), 503), (DatabaseUnavailable(), 503),
    ],
)
def test_maps_domain_errors_to_status(error, status):
    client, _ = build(error)

    response = client.get("/weather/current?city=x", headers=AUTH)

    assert response.status_code == status
    assert response.json()["detail"]


def test_health_reflects_database_without_token():
    client, repository = build()

    assert client.get("/health").status_code == 200
    repository.available = False
    assert client.get("/health").status_code == 503


def test_lists_stored_readings_filtered_by_country():
    client, repository = build()
    repository.save(make_reading())
    repository.save(make_reading(city_id=1, country="US"))

    def countries(query):
        return [r["country"] for r in client.get(f"/weather/history{query}", headers=AUTH).json()]

    assert countries("?city=curitiba&country=us") == ["US"]
    assert countries("?country=BR") == ["BR"]
    assert countries("?city=curitiba") == ["BR", "US"]


def test_list_rejects_invalid_country():
    client, _ = build()

    assert client.get("/weather/history?country=Brasil", headers=AUTH).status_code == 422


@pytest.mark.parametrize(
    ("query", "expected"),
    [
        ("", ("18.5 °C", "18.2 °C", "3.1 m/s")),
        ("&units=metric", ("18.5 °C", "18.2 °C", "3.1 m/s")),
        ("&units=imperial", ("65.3 °F", "64.76 °F", "6.93 mph")),
    ],
)
def test_readings_are_formatted_in_the_requested_units(query, expected):
    client, repository = build()

    current = client.get(f"/weather/current?city=Curitiba{query}", headers=AUTH).json()
    history = client.get(f"/weather/history?city=Curitiba{query}", headers=AUTH).json()

    for body in (current, history[0]):
        assert (body["temperature"], body["feels_like"], body["wind_speed"]) == expected
        assert (body["humidity"], body["pressure"]) == ("80%", "1015 hPa")
    assert repository.rows[0].temperature_c == 18.5  # stored values are never converted


@pytest.mark.parametrize("path", ["/weather/current?city=x&units=kelvin", "/weather/history?units=kelvin"])
def test_rejects_unknown_units(path):
    client, _ = build()

    assert client.get(path, headers=AUTH).status_code == 422


@pytest.mark.parametrize(
    ("query", "description"),
    [("", "nublado"), ("&lang=pt-br", "nublado"), ("&lang=en-us", "overcast clouds")],
)
def test_description_follows_the_requested_language(query, description):
    client, _ = build()

    current = client.get(f"/weather/current?city=Curitiba{query}", headers=AUTH).json()
    history = client.get(f"/weather/history?city=Curitiba{query}", headers=AUTH).json()

    assert current["description"] == history[0]["description"] == description


@pytest.mark.parametrize("path", ["/weather/current?city=x&lang=fr", "/weather/history?lang=fr"])
def test_rejects_unknown_language(path):
    client, _ = build()

    assert client.get(path, headers=AUTH).status_code == 422
