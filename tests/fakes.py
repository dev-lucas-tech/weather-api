from datetime import datetime, timezone

from app.schemas import Reading, StoredReading

OBSERVED_AT = datetime(2026, 12, 10, 12, 0, tzinfo=timezone.utc)


def make_reading(**overrides) -> Reading:
    values = {
        "city_id": 3464975, "city": "Curitiba", "country": "BR",
        "temperature_c": 18.5, "feels_like_c": 18.2, "humidity_pct": 80,
        "pressure_hpa": 1015, "wind_speed_ms": 3.1, "condition_code": 804, "description": "nublado",
        "observed_at": OBSERVED_AT,
    }
    return Reading(**(values | overrides))


class FakeClient:
    def __init__(self, error: Exception | None = None):
        self.calls: list[tuple[str, str | None]] = []
        self.error = error

    def fetch(self, city, country):
        self.calls.append((city, country))
        if self.error:
            raise self.error
        return make_reading()


class FakeRepository:
    """In-memory stand-in that keeps the (city_id, observed_at) uniqueness."""

    def __init__(self):
        self.rows: list[StoredReading] = []
        self.available = True
        self.recent: StoredReading | None = None
        self.lookups: list[tuple[str, str, int]] = []

    def save(self, reading):
        for row in self.rows:
            if (row.city_id, row.observed_at) == (reading.city_id, reading.observed_at):
                return row
        row = StoredReading(id=len(self.rows) + 1, collected_at=OBSERVED_AT, **reading.model_dump())
        self.rows.append(row)
        return row

    def find_recent(self, city, country, max_age_seconds):
        self.lookups.append((city, country, max_age_seconds))
        return self.recent

    def list(self, city, country, limit, offset):
        rows = [
            r for r in self.rows
            if (city is None or r.city.lower() == city.lower())
            and (country is None or r.country == country)
        ]
        return rows[offset : offset + limit]

    def ping(self):
        return self.available
