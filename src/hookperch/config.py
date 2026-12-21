import os
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

from hookperch.translation import LANGUAGES, detect_system_language


class ConfigError(Exception):
    def __init__(self, message_key: str, **values: object) -> None:
        super().__init__(message_key)
        self.message_key = message_key
        self.values = values


@dataclass(frozen=True)
class Config:
    database_path: Path
    proxy_count: int
    requests_per_minute: int
    urls_per_hour: int
    language: str


def load_config(environ: Mapping[str, str] = os.environ) -> Config:
    return Config(
        database_path=Path(environ.get("HOOKPERCH_DATABASE") or "hookperch.db"),
        proxy_count=read_number(environ, "HOOKPERCH_PROXY_COUNT", 0, range(6)),
        requests_per_minute=read_number(
            environ, "HOOKPERCH_REQUESTS_PER_MINUTE", 60, range(1, 10_001)
        ),
        urls_per_hour=read_number(environ, "HOOKPERCH_URLS_PER_HOUR", 10, range(1, 10_001)),
        language=read_language(environ),
    )


def read_number(environ: Mapping[str, str], name: str, default: int, allowed: range) -> int:
    value = environ.get(name) or str(default)
    if not value.isdecimal() or int(value) not in allowed:
        raise ConfigError(
            "config_number_invalid", name=name, minimum=allowed[0], maximum=allowed[-1]
        )
    return int(value)


def read_language(environ: Mapping[str, str]) -> str:
    language = environ.get("HOOKPERCH_LANGUAGE") or detect_system_language(environ)
    if language not in LANGUAGES:
        raise ConfigError("config_language_invalid", choices=", ".join(LANGUAGES))
    return language
