import pytest

from app.conditions import DESCRIPTIONS, Language, describe


def test_both_languages_cover_the_same_conditions():
    assert DESCRIPTIONS[Language.PT_BR].keys() == DESCRIPTIONS[Language.EN_US].keys()


@pytest.mark.parametrize(
    ("language", "text"), [(Language.PT_BR, "chuva moderada"), (Language.EN_US, "moderate rain")]
)
def test_describes_a_condition_code(language, text):
    assert describe(501, language, fallback="x") == text


def test_unknown_code_keeps_the_provider_text():
    assert describe(999, Language.EN_US, fallback="texto original") == "texto original"
