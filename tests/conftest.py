from contextlib import closing

import pytest

from hookperch.database import connect, initialize_database

START = 1_800_000_000


@pytest.fixture
def database_path(tmp_path):
    path = tmp_path / "data" / "test.db"
    initialize_database(path)
    return path


@pytest.fixture
def connection(database_path):
    with closing(connect(database_path)) as open_connection:
        yield open_connection
