from datetime import UTC, datetime

from flask import Flask, Response, g, request

from hookperch.translation import LANGUAGES, translate
from hookperch.views.services import get_services

THEMES = ("auto", "light", "dark")
PREFERENCE_COOKIE_SECONDS = 365 * 86400
PREFERENCES = {"lang": LANGUAGES, "theme": THEMES}
RECEIVING_BLUEPRINT = "receive"


def register_display(app: Flask) -> None:
    app.before_request(load_preferences)
    app.after_request(save_preferences)
    app.context_processor(build_template_helpers)
    app.jinja_env.filters["iso_time"] = lambda seconds: format_time(seconds, "%Y-%m-%dT%H:%M:%SZ")
    app.jinja_env.filters["utc_time"] = lambda seconds: format_time(seconds, "%Y-%m-%d %H:%M UTC")


def load_preferences() -> None:
    g.language = read_preference("lang") or guess_language()
    g.theme = read_preference("theme") or "auto"


def read_preference(name: str) -> str | None:
    candidates = (request.args.get(name), request.cookies.get(f"hookperch_{name}"))
    return next((value for value in candidates if value in PREFERENCES[name]), None)


def guess_language() -> str:
    return request.accept_languages.best_match(LANGUAGES) or get_services().config.language


def save_preferences(response: Response) -> Response:
    if request.blueprint == RECEIVING_BLUEPRINT:
        return response
    for name, allowed_values in PREFERENCES.items():
        if request.args.get(name) in allowed_values:
            response.set_cookie(
                f"hookperch_{name}",
                request.args[name],
                max_age=PREFERENCE_COOKIE_SECONDS,
                secure=request.is_secure,
                httponly=True,
                samesite="Lax",
            )
    return response


def build_template_helpers() -> dict[str, object]:
    language = g.language
    return {
        "language": language,
        "languages": LANGUAGES,
        "theme": g.theme,
        "themes": THEMES,
        "t": lambda key, **values: translate(language, key, **values),
        "file_size": lambda size: format_size(language, size),
    }


def format_time(seconds: float, pattern: str) -> str:
    return datetime.fromtimestamp(seconds, UTC).strftime(pattern)


def format_size(language: str, size: int) -> str:
    if size < 1024:
        return translate(language, "size_bytes", size=size)
    number = f"{size / 1024:.1f}"
    return translate(
        language, "size_kilobytes", size=number.replace(".", ",") if language == "fr" else number
    )
