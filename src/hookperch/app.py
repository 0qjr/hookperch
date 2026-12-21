from flask import Flask, Response, abort, render_template, request
from werkzeug.exceptions import HTTPException
from werkzeug.middleware.proxy_fix import ProxyFix

from hookperch.config import Config
from hookperch.database import initialize_database
from hookperch.views import pages, receive
from hookperch.views.display import register_display
from hookperch.views.services import build_services, close_connection

MAXIMUM_FORM_BYTES = 256 * 1024
READING_METHODS = ("GET", "HEAD", "OPTIONS")
TRUSTED_FETCH_SITES = (None, "same-origin", "none")
KNOWN_ERRORS = (404, 413, 429, 503)
RESPONSE_HEADERS = {
    "Content-Security-Policy": (
        "default-src 'none'; style-src 'self'; script-src 'self'; img-src 'self'; "
        "connect-src 'self'; form-action 'self'; frame-ancestors 'none'; base-uri 'none'"
    ),
    "Referrer-Policy": "no-referrer",
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
}


def create_app(config: Config) -> Flask:
    initialize_database(config.database_path)
    app = Flask("hookperch")
    app.url_map.merge_slashes = False
    app.url_map.redirect_defaults = False
    app.url_map.converters["any_path"] = receive.AnyPathConverter
    app.config["MAX_CONTENT_LENGTH"] = MAXIMUM_FORM_BYTES
    app.extensions["hookperch"] = build_services(config)
    register_display(app)
    app.before_request(reject_other_sites)
    app.after_request(add_response_headers)
    app.teardown_appcontext(close_connection)
    app.register_error_handler(HTTPException, show_error)
    app.register_blueprint(receive.blueprint)
    app.register_blueprint(pages.blueprint)
    if config.proxy_count:
        app.wsgi_app = ProxyFix(app.wsgi_app, x_for=config.proxy_count, x_proto=config.proxy_count)
    return app


def is_receiving() -> bool:
    return request.path.startswith("/in/")


def reject_other_sites() -> None:
    if is_receiving() or request.method in READING_METHODS:
        return
    if request.headers.get("Sec-Fetch-Site") not in TRUSTED_FETCH_SITES:
        abort(403)


def add_response_headers(response: Response) -> Response:
    for name, value in RESPONSE_HEADERS.items():
        response.headers.setdefault(name, value)
    if request.endpoint != "static":
        response.headers["Cache-Control"] = "no-store"
    return response


def show_error(error: HTTPException) -> Response:
    if is_receiving():
        response = Response(f"{error.name}\n", error.code, content_type="text/plain")
    else:
        code = error.code if error.code in KNOWN_ERRORS else "other"
        page = render_template("error.html", message_key=f"error_{code}")
        response = Response(page, error.code)
    if error.code == 429:
        response.headers["Retry-After"] = "60"
    return response
