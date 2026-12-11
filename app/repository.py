from collections.abc import Generator
from contextlib import contextmanager
from typing import Protocol

import psycopg
from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool

from app.errors import DatabaseUnavailable
from app.schemas import Reading, StoredReading


class ReadingRepository(Protocol):
    def save(self, reading: Reading) -> StoredReading: ...
    def find_recent(self, city: str, country: str, max_age_seconds: int) -> StoredReading | None: ...
    def list(
        self, city: str | None, country: str | None, limit: int, offset: int
    ) -> list[StoredReading]: ...
    def ping(self) -> bool: ...


INSERT = """
INSERT INTO weather_readings (city_id, city, country, temperature_c, feels_like_c,
    humidity_pct, pressure_hpa, wind_speed_ms, condition_code, description, observed_at)
VALUES (%(city_id)s, %(city)s, %(country)s, %(temperature_c)s, %(feels_like_c)s,
    %(humidity_pct)s, %(pressure_hpa)s, %(wind_speed_ms)s,
    %(condition_code)s, %(description)s, %(observed_at)s)
ON CONFLICT (city_id, observed_at) DO NOTHING
RETURNING *
"""

SELECT_EXISTING = """
SELECT * FROM weather_readings
WHERE city_id = %(city_id)s AND observed_at = %(observed_at)s
"""

SELECT_RECENT = """
SELECT * FROM weather_readings
WHERE city_key(city) = city_key(%(city)s) AND country = %(country)s
    AND collected_at > now() - make_interval(secs => %(max_age)s)
ORDER BY observed_at DESC LIMIT 1
"""

PAGE = "ORDER BY observed_at DESC, id DESC LIMIT %(limit)s OFFSET %(offset)s"
BY_CITY = "city_key(city) = city_key(%(city)s)"
BY_COUNTRY = "country = %(country)s"


class PostgresReadingRepository:
    def __init__(self, pool: ConnectionPool):
        self._pool = pool

    def save(self, reading: Reading) -> StoredReading:
        """Stores the reading, or returns the row already there for the same measurement."""
        values = reading.model_dump()
        with self._cursor() as cursor:
            row = cursor.execute(INSERT, values).fetchone()
            if row is None:
                row = cursor.execute(SELECT_EXISTING, values).fetchone()
        return StoredReading(**row)

    def find_recent(self, city: str, country: str, max_age_seconds: int) -> StoredReading | None:
        values = {"city": city, "country": country, "max_age": max_age_seconds}
        with self._cursor() as cursor:
            row = cursor.execute(SELECT_RECENT, values).fetchone()
        return StoredReading(**row) if row else None

    def list(
        self, city: str | None, country: str | None, limit: int, offset: int
    ) -> list[StoredReading]:
        # Only these constant clauses are joined into the SQL; values stay as parameters.
        filters = [clause for clause, value in ((BY_CITY, city), (BY_COUNTRY, country)) if value]
        where = f"WHERE {' AND '.join(filters)}" if filters else ""
        query = f"SELECT * FROM weather_readings {where} {PAGE}"
        values = {"city": city, "country": country, "limit": limit, "offset": offset}
        with self._cursor() as cursor:
            rows = cursor.execute(query, values).fetchall()
        return [StoredReading(**row) for row in rows]

    def ping(self) -> bool:
        try:
            with self._cursor() as cursor:
                cursor.execute("SELECT 1")
        except DatabaseUnavailable:
            return False
        return True

    @contextmanager
    def _cursor(self) -> Generator[psycopg.Cursor, None, None]:
        try:
            with self._pool.connection() as connection:
                with connection.cursor(row_factory=dict_row) as cursor:
                    yield cursor
        except psycopg.OperationalError:
            raise DatabaseUnavailable from None
