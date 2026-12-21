import logging
import sqlite3
import threading
import time
from contextlib import closing
from pathlib import Path

from hookperch.bins import delete_expired_bins
from hookperch.database import connect

CLEANING_PERIOD_SECONDS = 60
logger = logging.getLogger("hookperch")


def start_cleaning(database_path: Path) -> None:
    threading.Thread(
        target=clean_forever, args=(database_path,), name="cleaning", daemon=True
    ).start()


def clean_forever(database_path: Path) -> None:
    while True:
        clean_once(database_path, int(time.time()))
        time.sleep(CLEANING_PERIOD_SECONDS)


def clean_once(database_path: Path, now: int) -> None:
    try:
        with closing(connect(database_path)) as connection:
            count = delete_expired_bins(connection, now)
    except sqlite3.OperationalError:
        logger.exception("Expired URLs could not be deleted")
        return
    if count:
        logger.info("Deleted %d expired URLs", count)
