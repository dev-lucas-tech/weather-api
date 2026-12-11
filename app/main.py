import logging
from contextlib import asynccontextmanager

import httpx
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from psycopg_pool import ConnectionPool

from app.config import Settings
from app.errors import AppError
from app.openweather import OpenWeatherClient
from app.repository import PostgresReadingRepository, ReadingRepository
from app.routes import health, weather
from app.service import WeatherService

logger = logging.getLogger("weather_api")


def configure_logging() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    # httpx logs full URLs at INFO, and the OpenWeather URL carries the API key.
    logging.getLogger("httpx").setLevel(logging.WARNING)


def create_app(
    api_token: str | None = None,
    service: WeatherService | None = None,
    repository: ReadingRepository | None = None,
) -> FastAPI:
    """Builds the application. Tests pass fakes; production reads the environment."""
    configure_logging()
    resources = []

    if service is None:
        settings = Settings()
        pool = ConnectionPool(
            kwargs={
                "host": settings.db_host,
                "port": settings.db_port,
                "dbname": settings.db_name,
                "user": settings.db_user,
                "password": settings.app_db_password.get_secret_value(),
                "connect_timeout": 5,
            },
            check=ConnectionPool.check_connection,
            timeout=5,
            open=False,
        )
        http = httpx.Client()
        resources = [pool, http]
        client = OpenWeatherClient(http, settings.openweather_api_key.get_secret_value())
        repository = PostgresReadingRepository(pool)
        service = WeatherService(client, repository, settings.cache_ttl_seconds)
        api_token = settings.api_token.get_secret_value()

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        if resources:
            resources[0].open()
        yield
        for resource in resources:
            resource.close()

    app = FastAPI(title="Weather API", version="1.0.0", lifespan=lifespan)
    app.state.api_token = api_token
    app.state.service = service
    app.state.repository = repository
    app.include_router(weather)
    app.include_router(health)

    @app.exception_handler(AppError)
    def handle_app_error(request: Request, error: AppError) -> JSONResponse:
        logger.warning("%s on %s", type(error).__name__, request.url.path)
        return JSONResponse(status_code=error.status_code, content={"detail": error.detail})

    @app.middleware("http")
    async def log_request(request: Request, call_next):
        # No client address or query string: nothing personal ends up in the logs.
        response = await call_next(request)
        logger.info("%s %s %s", request.method, request.url.path, response.status_code)
        return response

    return app
