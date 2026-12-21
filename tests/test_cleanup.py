from hookperch.bins import create_bin, find_bin_to_view
from hookperch.captures import IncomingRequest, save_capture
from hookperch.cleanup import clean_once
from tests.conftest import START

MARKER = b"private-content-to-erase"


def store_marker(connection, now):
    view_id = create_bin(connection, now)
    found = find_bin_to_view(connection, view_id, now)
    incoming = IncomingRequest("POST", "/in/abc", [], MARKER * 2000)
    save_capture(connection, found.id, incoming, now)
    return view_id


def read_files(database_path):
    return b"".join(path.read_bytes() for path in database_path.parent.iterdir())


def test_expired_data_is_erased_from_the_files(connection, database_path):
    store_marker(connection, START)
    assert MARKER in read_files(database_path)
    clean_once(database_path, START + 86400)
    assert MARKER not in read_files(database_path)
    assert connection.execute("SELECT count(*) FROM captures").fetchone()[0] == 0


def test_active_url_is_kept(connection, database_path):
    view_id = store_marker(connection, START)
    clean_once(database_path, START + 86399)
    assert find_bin_to_view(connection, view_id, START)
    assert MARKER in read_files(database_path)


def test_unavailable_database_does_not_stop_the_cleaning(tmp_path, caplog):
    clean_once(tmp_path / "missing" / "test.db", START)
    assert "could not be deleted" in caplog.text
