import re
from contextlib import closing

import pytest

from hookperch.app import create_app
from hookperch.config import Config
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


@pytest.fixture
def make_app(database_path):
    def make(**changes):
        values = {
            "database_path": database_path,
            "proxy_count": 0,
            "requests_per_minute": 1000,
            "urls_per_hour": 1000,
            "language": "en",
        }
        return create_app(Config(**{**values, **changes}))

    return make


@pytest.fixture
def app(make_app):
    return make_app()


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def addresses(client):
    view = client.post("/").location
    send_id = re.search(r'data-send-id="([^"]+)"', client.get(view).text)[1]
    return f"/in/{send_id}", view
