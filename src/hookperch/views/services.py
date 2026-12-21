import sqlite3
import threading
from dataclasses import dataclass

from flask import current_app, g

from hookperch.config import Config
from hookperch.database import connect
from hookperch.limits import RateLimiter
from hookperch.live import LiveUpdates

MAXIMUM_DELAYED_RESPONSES = 10


@dataclass(frozen=True)
class Services:
    config: Config
    request_limiter: RateLimiter
    creation_limiter: RateLimiter
    live_updates: LiveUpdates
    delayed_responses: threading.BoundedSemaphore


def build_services(config: Config) -> Services:
    return Services(
        config=config,
        request_limiter=RateLimiter(config.requests_per_minute, window_seconds=60),
        creation_limiter=RateLimiter(config.urls_per_hour, window_seconds=3600),
        live_updates=LiveUpdates(),
        delayed_responses=threading.BoundedSemaphore(MAXIMUM_DELAYED_RESPONSES),
    )


def get_services() -> Services:
    return current_app.extensions["hookperch"]


def get_connection() -> sqlite3.Connection:
    if "connection" not in g:
        g.connection = connect(get_services().config.database_path)
    return g.connection


def close_connection(error: BaseException | None = None) -> None:
    connection = g.pop("connection", None)
    if connection is not None:
        connection.close()
