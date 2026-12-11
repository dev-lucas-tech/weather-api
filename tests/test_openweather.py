import logging

import httpx
import pytest

from app.errors import CityNotFound, UpstreamError, UpstreamRateLimited, UpstreamTimeout
from app.openweather import OpenWeatherClient
from tests.fakes import OBSERVED_AT, make_reading

API_KEY = "super-secret-key"
PAYLOAD = {
    "id": 3464975, "name": "Curitiba", "sys": {"country": "BR"},
    "main": {"temp": 18.5, "feels_like": 18.2, "humidity": 80, "pressure": 1015},
    "wind": {"speed": 3.1}, "weather": [{"id": 804, "description": "nublado"}],
    "dt": int(OBSERVED_AT.timestamp()),
}


def client_for(handler) -> OpenWeatherClient:
    return OpenWeatherClient(httpx.Client(transport=httpx.MockTransport(handler)), API_KEY)


def test_sends_dynamic_parameters_and_key():
    seen = {}

    def handler(request):
        seen.update(request.url.params)
        return httpx.Response(200, json=PAYLOAD)

    client_for(handler).fetch("Curitiba", "BR")

    assert seen == {"q": "Curitiba,BR", "appid": API_KEY, "units": "metric", "lang": "pt_br"}


def test_maps_payload_to_reading():
    client = client_for(lambda request: httpx.Response(200, json=PAYLOAD))

    assert client.fetch("Curitiba", None) == make_reading()


@pytest.mark.parametrize(
    ("status", "error"),
    [(404, CityNotFound), (401, UpstreamError), (429, UpstreamRateLimited), (500, UpstreamError)],
)
def test_translates_error_status(status, error):
    client = client_for(lambda request: httpx.Response(status, json={}))

    with pytest.raises(error):
        client.fetch("Curitiba", None)


@pytest.mark.parametrize("body", [b"not json", b"{}", b"[]"])
def test_rejects_malformed_payload(body):
    client = client_for(lambda request: httpx.Response(200, content=body))

    with pytest.raises(UpstreamError):
        client.fetch("Curitiba", None)


@pytest.mark.parametrize(
    ("raised", "error"), [(httpx.ReadTimeout, UpstreamTimeout), (httpx.ConnectError, UpstreamError)]
)
def test_translates_network_failures(raised, error):
    def handler(request):
        raise raised("failed", request=request)

    with pytest.raises(error):
        client_for(handler).fetch("Curitiba", None)


def test_api_key_is_never_logged(caplog):
    from app.main import configure_logging

    configure_logging()
    caplog.set_level(logging.INFO)

    client_for(lambda request: httpx.Response(200, json=PAYLOAD)).fetch("Curitiba", None)

    assert API_KEY not in caplog.text
