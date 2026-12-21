from pathlib import Path

import pytest

from hookperch.config import ConfigError, load_config


def test_defaults_need_no_variable():
    config = load_config({"LANG": "fr_FR.UTF-8"})
    assert config.database_path == Path("hookperch.db")
    assert (config.proxy_count, config.requests_per_minute, config.urls_per_hour) == (0, 60, 10)
    assert config.language == "fr"


def test_values_are_read_from_the_environment():
    config = load_config({"HOOKPERCH_REQUESTS_PER_MINUTE": "5", "HOOKPERCH_LANGUAGE": "en"})
    assert config.requests_per_minute == 5


@pytest.mark.parametrize(
    ("name", "value"),
    [
        ("HOOKPERCH_PROXY_COUNT", "6"),
        ("HOOKPERCH_PROXY_COUNT", "-1"),
        ("HOOKPERCH_REQUESTS_PER_MINUTE", "0"),
        ("HOOKPERCH_URLS_PER_HOUR", "many"),
        ("HOOKPERCH_LANGUAGE", "de"),
    ],
)
def test_invalid_values_are_refused(name, value):
    with pytest.raises(ConfigError):
        load_config({name: value})
