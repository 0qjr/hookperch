import json
import locale
import os
from collections.abc import Mapping
from functools import lru_cache
from importlib.resources import files

LANGUAGES = ("en", "fr")
FALLBACK_LANGUAGE = "en"
LOCALE_VARIABLES = ("LC_ALL", "LC_MESSAGES", "LANG")


@lru_cache
def load_messages(language: str) -> dict[str, str]:
    source = files("hookperch") / "locales" / f"{language}.json"
    return json.loads(source.read_text(encoding="utf-8"))


def translate(language: str, key: str, **values: object) -> str:
    return load_messages(language)[key].format(**values)


def translate_count(language: str, key: str, count: int, **values: object) -> str:
    singular = count < 2 if language == "fr" else count == 1
    suffix = "one" if singular else "other"
    return translate(language, f"{key}_{suffix}", count=count, **values)


def detect_system_language(environ: Mapping[str, str] = os.environ) -> str:
    configured = next((environ[name] for name in LOCALE_VARIABLES if environ.get(name)), None)
    system_locale = configured or locale.getlocale()[0] or ""
    return "fr" if system_locale.lower().startswith("fr") else FALLBACK_LANGUAGE
