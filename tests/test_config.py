import pytest
from pydantic import ValidationError

from app.config import Settings

VALID = {"openweather_api_key": "key", "api_token": "x" * 16, "app_db_password": "secret"}


@pytest.mark.parametrize(
    "override", [{"api_token": "short"}, {"openweather_api_key": ""}, {"app_db_password": ""}]
)
def test_refuses_to_start_with_weak_or_missing_secrets(override):
    with pytest.raises(ValidationError):
        Settings(**(VALID | override))


def test_secrets_are_not_exposed_in_repr():
    assert "x" * 16 not in repr(Settings(**VALID))
