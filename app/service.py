import time
from collections.abc import Callable
from threading import Lock
from typing import Protocol

from cachetools import TTLCache

from app.repository import ReadingRepository
from app.schemas import Reading, StoredReading

CACHE_MAX_ENTRIES = 1000


class WeatherClient(Protocol):
    def fetch(self, city: str, country: str | None) -> Reading: ...


class WeatherService:
    def __init__(
        self,
        client: WeatherClient,
        repository: ReadingRepository,
        cache_ttl_seconds: int,
        timer: Callable[[], float] = time.monotonic,
    ):
        self._client = client
        self._repository = repository
        self._ttl = cache_ttl_seconds
        self._cache = TTLCache(maxsize=CACHE_MAX_ENTRIES, ttl=cache_ttl_seconds, timer=timer)
        self._lock = Lock()  # TTLCache is not thread-safe

    def current(self, city: str, country: str | None) -> StoredReading:
        """Returns a recent reading, asking the provider only when there is none."""
        city, country = city.strip(), (country or "").upper()
        key = (city.casefold(), country)
        with self._lock:
            cached = self._cache.get(key)
        if cached:
            return cached

        reading = None
        # Without a country the name is ambiguous, so only the provider can resolve it.
        # US names repeat across states ("Springfield,IL"), which stored rows do not record.
        if country and country != "US":
            reading = self._repository.find_recent(city, country, self._ttl)
        if reading is None:
            reading = self._repository.save(self._client.fetch(city, country or None))
        with self._lock:
            self._cache[key] = reading
        return reading

    def list(
        self, city: str | None, country: str | None, limit: int, offset: int
    ) -> list[StoredReading]:
        city = city.strip() if city else None
        return self._repository.list(city, country.upper() if country else None, limit, offset)
