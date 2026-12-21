import secrets
import sqlite3
from collections.abc import Mapping
from dataclasses import dataclass

from hookperch.database import empty_journal, transaction

LIFETIME_SECONDS = 24 * 3600
MAXIMUM_BINS = 1000
IDENTIFIER_BYTES = 24
RESPONSE_TYPES = ("text/plain", "application/json")
MINIMUM_STATUS = 200
MAXIMUM_STATUS = 599
MAXIMUM_DELAY_SECONDS = 10
MAXIMUM_RESPONSE_BYTES = 64 * 1024


class InvalidResponse(ValueError):
    pass


class TooManyBins(Exception):
    pass


@dataclass(frozen=True)
class CustomResponse:
    status: int = 200
    content_type: str = "text/plain"
    body: str = "OK"
    delay: int = 0


@dataclass(frozen=True)
class Bin:
    id: int
    send_id: str
    view_id: str
    expires_at: int
    response: CustomResponse


def create_bin(connection: sqlite3.Connection, now: int) -> str:
    response = CustomResponse()
    view_id = secrets.token_urlsafe(IDENTIFIER_BYTES)
    with transaction(connection):
        (count,) = connection.execute(
            "SELECT count(*) FROM bins WHERE expires_at > ?", (now,)
        ).fetchone()
        if count >= MAXIMUM_BINS:
            raise TooManyBins
        connection.execute(
            "INSERT INTO bins (send_id, view_id, created_at, expires_at, response_status,"
            " response_type, response_body, response_delay) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (
                secrets.token_urlsafe(IDENTIFIER_BYTES),
                view_id,
                now,
                now + LIFETIME_SECONDS,
                response.status,
                response.content_type,
                response.body,
                response.delay,
            ),
        )
    return view_id


def find_bin_to_send(connection: sqlite3.Connection, send_id: str, now: int) -> Bin | None:
    row = connection.execute(
        "SELECT * FROM bins WHERE send_id = ? AND expires_at > ?", (send_id, now)
    ).fetchone()
    return build_bin(row) if row else None


def find_bin_to_view(connection: sqlite3.Connection, view_id: str, now: int) -> Bin | None:
    row = connection.execute(
        "SELECT * FROM bins WHERE view_id = ? AND expires_at > ?", (view_id, now)
    ).fetchone()
    return build_bin(row) if row else None


def build_bin(row: sqlite3.Row) -> Bin:
    response = CustomResponse(
        row["response_status"], row["response_type"], row["response_body"], row["response_delay"]
    )
    return Bin(row["id"], row["send_id"], row["view_id"], row["expires_at"], response)


def read_response_form(form: Mapping[str, str]) -> CustomResponse:
    content_type = form.get("content_type", "")
    body = form.get("body", "").replace("\r\n", "\n")
    if content_type not in RESPONSE_TYPES:
        raise InvalidResponse("response_type_invalid")
    if len(body.encode()) > MAXIMUM_RESPONSE_BYTES:
        raise InvalidResponse("response_body_invalid")
    return CustomResponse(
        status=read_number(form, "status", MINIMUM_STATUS, MAXIMUM_STATUS),
        content_type=content_type,
        body=body,
        delay=read_number(form, "delay", 0, MAXIMUM_DELAY_SECONDS),
    )


def read_number(form: Mapping[str, str], name: str, minimum: int, maximum: int) -> int:
    value = form.get(name, "")
    if not value.isdecimal() or not minimum <= int(value) <= maximum:
        raise InvalidResponse(f"response_{name}_invalid")
    return int(value)


def save_response(connection: sqlite3.Connection, bin_id: int, response: CustomResponse) -> None:
    connection.execute(
        "UPDATE bins SET response_status = ?, response_type = ?, response_body = ?,"
        " response_delay = ? WHERE id = ?",
        (response.status, response.content_type, response.body, response.delay, bin_id),
    )


def delete_bin(connection: sqlite3.Connection, bin_id: int) -> None:
    connection.execute("DELETE FROM bins WHERE id = ?", (bin_id,))
    empty_journal(connection)


def delete_expired_bins(connection: sqlite3.Connection, now: int) -> int:
    count = connection.execute("DELETE FROM bins WHERE expires_at <= ?", (now,)).rowcount
    empty_journal(connection)
    return count
