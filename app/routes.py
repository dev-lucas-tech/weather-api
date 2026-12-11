import secrets
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response, Security
from fastapi.security import APIKeyHeader

from app.conditions import Language
from app.schemas import Units, WeatherResponse
from app.service import WeatherService

# Rejects blank values and NUL bytes, which PostgreSQL cannot store.
CITY_PATTERN = r"^[^\x00]*[^\s\x00][^\x00]*$"
City = Annotated[str, Query(min_length=1, max_length=100, pattern=CITY_PATTERN)]

Country = Annotated[str, Query(pattern="^[A-Za-z]{2}$")]

api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)


def require_token(request: Request, token: str | None = Security(api_key_header)) -> None:
    expected = request.app.state.api_token
    if token is None or not secrets.compare_digest(token.encode(), expected.encode()):
        raise HTTPException(status_code=401, detail="Token ausente ou inválido.")


def get_service(request: Request) -> WeatherService:
    return request.app.state.service


Service = Annotated[WeatherService, Depends(get_service)]

weather = APIRouter(prefix="/weather", tags=["weather"], dependencies=[Depends(require_token)])
health = APIRouter(tags=["health"])


@weather.get("/current")
def current_weather(
    service: Service,
    city: City,
    country: Country | None = None,
    units: Units = Units.METRIC,
    lang: Language = Language.PT_BR,
) -> WeatherResponse:
    """Clima atual: usa uma leitura recente ou busca na OpenWeather e grava."""
    return WeatherResponse.from_reading(service.current(city, country), units, lang)


@weather.get("/history")
def list_readings(
    service: Service,
    city: City | None = None,
    country: Country | None = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0, le=1_000_000)] = 0,
    units: Units = Units.METRIC,
    lang: Language = Language.PT_BR,
) -> list[WeatherResponse]:
    """Lista as leituras gravadas, mais recentes primeiro."""
    readings = service.list(city, country, limit, offset)
    return [WeatherResponse.from_reading(reading, units, lang) for reading in readings]


@health.get("/health")
def check_health(request: Request, response: Response) -> dict[str, str]:
    if request.app.state.repository.ping():
        return {"status": "ok"}
    response.status_code = 503
    return {"status": "database unavailable"}
