import time

from flask import Blueprint, Response, abort, redirect, render_template, request, url_for

from hookperch.bins import (
    RESPONSE_TYPES,
    Bin,
    CustomResponse,
    InvalidResponse,
    TooManyBins,
    create_bin,
    delete_bin,
    find_bin_to_view,
    read_response_form,
    save_response,
)
from hookperch.captures import Capture, delete_capture, find_capture, list_captures
from hookperch.curl import build_curl_command
from hookperch.limits import group_address
from hookperch.live import GONE, stream_signals
from hookperch.views.services import close_connection, get_connection, get_services

blueprint = Blueprint("pages", __name__)


@blueprint.get("/")
def show_home() -> str:
    return render_template("home.html")


@blueprint.get("/healthz")
def show_health() -> Response:
    get_connection().execute("SELECT count(*) FROM bins").fetchone()
    return Response("ok", content_type="text/plain")


@blueprint.post("/")
def create() -> Response:
    if not get_services().creation_limiter.accept(request.remote_addr, time.monotonic()):
        abort(429)
    try:
        view_id = create_bin(get_connection(), int(time.time()))
    except TooManyBins:
        abort(503)
    return redirect(url_for("pages.show_bin", view_id=view_id), 303)


@blueprint.get("/view/<view_id>")
def show_bin(view_id: str) -> str:
    return render_bin(load_bin(view_id))


@blueprint.post("/view/<view_id>/response")
def change_response(view_id: str) -> Response | tuple[str, int]:
    current = load_bin(view_id)
    try:
        response = read_response_form(request.form)
    except InvalidResponse as error:
        return render_bin(current, error_key=str(error)), 400
    save_response(get_connection(), current.id, response)
    return redirect(url_for("pages.show_bin", view_id=view_id, saved=1), 303)


@blueprint.post("/view/<view_id>/delete")
def delete(view_id: str) -> Response:
    current = load_bin(view_id)
    delete_bin(get_connection(), current.id)
    get_services().live_updates.publish(current.id, GONE)
    return redirect(url_for("pages.show_home"), 303)


@blueprint.post("/view/<view_id>/requests/<int:capture_id>/delete")
def delete_request(view_id: str, capture_id: int) -> Response:
    current = load_bin(view_id)
    delete_capture(get_connection(), current.id, capture_id)
    get_services().live_updates.publish(current.id)
    return redirect(url_for("pages.show_bin", view_id=view_id), 303)


@blueprint.get("/view/<view_id>/requests/<int:capture_id>/body")
def download_body(view_id: str, capture_id: int) -> Response:
    capture = find_capture(get_connection(), load_bin(view_id).id, capture_id)
    if capture is None:
        abort(404)
    disposition = f'attachment; filename="request-{capture.id}.bin"'
    return Response(
        capture.body,
        content_type="application/octet-stream",
        headers={"Content-Disposition": disposition},
    )


@blueprint.get("/view/<view_id>/events")
def stream_events(view_id: str) -> Response:
    current = load_bin(view_id)
    close_connection()
    live_updates = get_services().live_updates
    subscriber = live_updates.subscribe(current.id, group_address(request.remote_addr))
    if subscriber is None:
        abort(503)
    response = Response(
        stream_signals(subscriber, current.expires_at),
        content_type="text/event-stream",
        headers={"X-Accel-Buffering": "no"},
    )
    response.call_on_close(lambda: live_updates.unsubscribe(subscriber))
    return response


def load_bin(view_id: str) -> Bin:
    found = find_bin_to_view(get_connection(), view_id, int(time.time()))
    if found is None:
        abort(404)
    return found


def render_bin(current: Bin, error_key: str | None = None) -> str:
    address = url_for("receive.receive_request", send_id=current.send_id)
    summaries = list_captures(get_connection(), current.id, address)
    requested_id = request.args.get("request", type=int)
    selected = find_selected(current, requested_id) if requested_id else None
    if selected is None and summaries:
        selected = find_selected(current, summaries[0].id)
    return render_template(
        "bin.html",
        bin=current,
        send_url=request.host_url.rstrip("/") + address,
        summaries=summaries,
        selected=selected,
        curl_command=build_curl_command(selected, request.host_url) if selected else None,
        response=read_submitted_response(current) if error_key else current.response,
        response_types=RESPONSE_TYPES,
        error_key=error_key,
        is_saved="saved" in request.args,
    )


def find_selected(current: Bin, capture_id: int) -> Capture | None:
    return find_capture(get_connection(), current.id, capture_id)


def read_submitted_response(current: Bin) -> CustomResponse:
    return CustomResponse(
        request.form.get("status", ""),
        request.form.get("content_type", current.response.content_type),
        request.form.get("body", ""),
        request.form.get("delay", ""),
    )
