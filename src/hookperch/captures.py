import json
import re
import sqlite3
from dataclasses import dataclass
from functools import cached_property
from urllib.parse import parse_qsl

from hookperch.database import empty_journal, transaction
from hookperch.formatting import format_json

MAXIMUM_REQUEST_BYTES = 256 * 1024
MAXIMUM_CAPTURES = 100
BINARY_CHARACTERS = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f]")
Headers = list[tuple[str, str]]


@dataclass(frozen=True)
class IncomingRequest:
    method: str
    target: str
    headers: Headers
    body: bytes


@dataclass(frozen=True)
class CaptureSummary:
    id: int
    received_at: int
    method: str
    path: str
    size: int


@dataclass(frozen=True)
class Capture(IncomingRequest):
    id: int
    received_at: int

    @cached_property
    def parameters(self) -> list[tuple[str, str]]:
        return parse_qsl(self.target.partition("?")[2], keep_blank_values=True)

    @cached_property
    def text(self) -> str | None:
        try:
            text = self.body.decode()
        except UnicodeDecodeError:
            return None
        return None if BINARY_CHARACTERS.search(text) else text

    @cached_property
    def formatted_json(self) -> str | None:
        return format_json(self.text) if self.text else None


def measure_request(target: str, headers: Headers, body: bytes) -> int:
    header_size = sum(len(name) + len(value) for name, value in headers)
    return len(target) + header_size + len(body)


def save_capture(
    connection: sqlite3.Connection, bin_id: int, incoming: IncomingRequest, received_at: int
) -> None:
    with transaction(connection):
        connection.execute(
            "INSERT INTO captures (bin_id, received_at, method, target, headers, body)"
            " VALUES (?, ?, ?, ?, ?, ?)",
            (
                bin_id,
                received_at,
                incoming.method,
                incoming.target,
                json.dumps(incoming.headers),
                incoming.body,
            ),
        )
        connection.execute(
            "DELETE FROM captures WHERE bin_id = ? AND id NOT IN"
            " (SELECT id FROM captures WHERE bin_id = ? ORDER BY id DESC LIMIT ?)",
            (bin_id, bin_id, MAXIMUM_CAPTURES),
        )


def list_captures(
    connection: sqlite3.Connection, bin_id: int, address: str
) -> list[CaptureSummary]:
    rows = connection.execute(
        "SELECT id, received_at, method, target, length(body) AS size FROM captures"
        " WHERE bin_id = ? ORDER BY id DESC",
        (bin_id,),
    )
    return [
        CaptureSummary(
            row["id"],
            row["received_at"],
            row["method"],
            row["target"].removeprefix(address) or "/",
            row["size"],
        )
        for row in rows
    ]


def find_capture(connection: sqlite3.Connection, bin_id: int, capture_id: int) -> Capture | None:
    row = connection.execute(
        "SELECT * FROM captures WHERE bin_id = ? AND id = ?", (bin_id, capture_id)
    ).fetchone()
    if row is None:
        return None
    return Capture(
        method=row["method"],
        target=row["target"],
        headers=[(name, value) for name, value in json.loads(row["headers"])],
        body=row["body"],
        id=row["id"],
        received_at=row["received_at"],
    )


def delete_capture(connection: sqlite3.Connection, bin_id: int, capture_id: int) -> None:
    connection.execute("DELETE FROM captures WHERE bin_id = ? AND id = ?", (bin_id, capture_id))
    empty_journal(connection)
