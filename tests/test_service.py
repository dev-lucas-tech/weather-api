from app.service import WeatherService
from tests.fakes import FakeClient, FakeRepository, make_reading


class Clock:
    now = 0.0

    def __call__(self):
        return self.now


def build(ttl=600):
    client, repository, clock = FakeClient(), FakeRepository(), Clock()
    return WeatherService(client, repository, ttl, timer=clock), client, clock


def test_repeated_request_within_ttl_does_not_call_provider():
    service, client, clock = build()

    first = service.current("Curitiba", "BR")
    clock.now = 599
    second = service.current(" curitiba ", "br")

    assert second == first
    assert len(client.calls) == 1


def test_calls_provider_again_after_ttl():
    service, client, clock = build()

    service.current("Curitiba", None)
    clock.now = 601
    service.current("Curitiba", None)

    assert len(client.calls) == 2


def test_country_is_part_of_the_cache_key():
    service, client, _ = build()

    service.current("Curitiba", None)
    service.current("Curitiba", "BR")

    assert len(client.calls) == 2


def test_recent_reading_in_database_avoids_provider():
    client, repository = FakeClient(), FakeRepository()
    repository.recent = repository.save(make_reading())
    service = WeatherService(client, repository, 600)

    assert service.current(" Curitiba ", "br") == repository.recent
    assert repository.lookups == [("Curitiba", "BR", 600)]
    assert client.calls == []


def test_database_is_not_searched_without_country():
    # The same name exists in several countries; only the provider picks the default one.
    client, repository = FakeClient(), FakeRepository()
    service = WeatherService(client, repository, 600)

    service.current("Paris", None)

    assert repository.lookups == []
    assert len(client.calls) == 1


def test_history_filter_ignores_surrounding_spaces():
    client, repository = FakeClient(), FakeRepository()
    repository.save(make_reading())
    service = WeatherService(client, repository, 600)

    assert len(service.list(" Curitiba ", None, 20, 0)) == 1


def test_database_is_not_searched_for_us_cities():
    # Several states share a city name, and the stored row does not say which was asked.
    client, repository = FakeClient(), FakeRepository()
    service = WeatherService(client, repository, 600)

    service.current("Springfield", "us")

    assert repository.lookups == []
    assert len(client.calls) == 1
