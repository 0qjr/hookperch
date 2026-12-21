import re
import sqlite3
import time

from flask import Blueprint, Response, abort, request
from werkzeug.routing import BaseConverter

from hookperch.bins import CustomResponse, find_bin_to_send
from hookperch.captures import (
    MAXIMUM_REQUEST_BYTES,
    Headers,
    IncomingRequest,
    measure_request,
    save_capture,
)
from hookperch.views.services import close_connection, get_connection, get_services

ORIGIN = re.compile(r"[a-z][a-z0-9+.-]*://[^/?]*", re.IGNORECASE)
STATUSES_WITHOUT_BODY = (204, 205, 304)
METHODS = ("GET", "HEAD", "POST", "PUT", "PATCH", "DELETE", "OPTIONS")
RESPONSE_HEADERS = {
    "Content-Security-Policy": "default-src 'none'; sandbox; frame-ancestors 'none'",
    "X-Content-Type-Options": "nosniff",
    "Cache-Control": "no-store",
}
blueprint = Blueprint("receive", __name__)


class AnyPathConverter(BaseConverter):
    regex = ".*"
    part_isolating = False


@blueprint.route("/in/<send_id>", defaults={"path": ""}, methods=METHODS)
@blueprint.route("/in/<send_id>/", defaults={"path": ""}, methods=METHODS)
@blueprint.route("/in/<send_id>/<any_path:path>", methods=METHODS)
def receive_request(send_id: str, path: str) -> Response:
    services = get_services()
    if not services.request_limiter.accept(request.remote_addr, time.monotonic()):
        abort(429)
    found = find_bin_to_send(get_connection(), send_id, int(time.time()))
    if found is None:
        abort(404)
    try:
        save_capture(get_connection(), found.id, read_request(), time.time_ns() // 1_000_000)
    except sqlite3.IntegrityError:
        abort(404)
    close_connection()
    services.live_updates.publish(found.id)
    wait_before_response(found.response.delay)
    return build_response(found.response)


def read_request() -> IncomingRequest:
    request.max_content_length = MAXIMUM_REQUEST_BYTES
    body = request.get_data(cache=False)
    headers = read_headers()
    target = read_target()
    if measure_request(target, headers, body) > MAXIMUM_REQUEST_BYTES:
        abort(413)
    return IncomingRequest(request.method, target, headers, body)


def read_headers() -> Headers:
    return [(name, decode_header(value)) for name, value in request.headers.items()]


def decode_header(value: str) -> str:
    return value.encode("latin-1", errors="replace").decode(errors="replace")


def read_target() -> str:
    raw_target = request.environ.get("RAW_URI") or request.environ.get("REQUEST_URI")
    if not raw_target:
        return request.full_path.removesuffix("?")
    return ORIGIN.sub("", raw_target, count=1) if raw_target[0] != "/" else raw_target


def wait_before_response(delay: int) -> None:
    slots = get_services().delayed_responses
    if delay and slots.acquire(blocking=False):
        try:
            time.sleep(delay)
        finally:
            slots.release()


def build_response(custom: CustomResponse) -> Response:
    return Response(
        "" if custom.status in STATUSES_WITHOUT_BODY else custom.body,
        status=custom.status,
        content_type=f"{custom.content_type}; charset=utf-8",
        headers=RESPONSE_HEADERS,
    )
