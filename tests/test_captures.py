import pytest

from hookperch.bins import create_bin, find_bin_to_view
from hookperch.captures import (
    IncomingRequest,
    delete_capture,
    find_capture,
    list_captures,
    save_capture,
)
from tests.conftest import START

ADDRESS = "/in/abc"


@pytest.fixture
def bin_id(connection):
    return find_bin_to_view(connection, create_bin(connection, START), START).id


@pytest.fixture
def store(connection, bin_id):
    def save(body=b"", target=ADDRESS, headers=()):
        save_capture(
            connection, bin_id, IncomingRequest("POST", target, list(headers), body), START
        )
        return list_captures(connection, bin_id, ADDRESS)[0].id

    return save


def test_request_is_kept_as_received(connection, bin_id, store):
    headers = [("X-Name", "one"), ("X-Name", "two")]
    capture_id = store(b'{"a": 1.10}', "/in/abc/orders?id=1&id=2&empty=", headers)
    capture = find_capture(connection, bin_id, capture_id)
    assert capture.headers == headers
    assert capture.parameters == [("id", "1"), ("id", "2"), ("empty", "")]
    assert capture.text == '{"a": 1.10}'
    assert capture.formatted_json == '{\n  "a": 1.10\n}'


def test_only_the_last_100_requests_are_kept(connection, bin_id, store):
    ids = [store(str(index).encode()) for index in range(103)]
    kept = list_captures(connection, bin_id, ADDRESS)
    assert [item.id for item in kept] == ids[:2:-1]


def test_list_shows_the_path_after_the_address(connection, bin_id, store):
    store(target="/in/abc")
    store(target="/in/abc/github?x=1")
    paths = [item.path for item in list_captures(connection, bin_id, ADDRESS)]
    assert paths == ["/github?x=1", "/"]


@pytest.mark.parametrize("body", [b"\x89PNG\r\n", b"\xff\xfe", b"a\x00b"])
def test_binary_body_has_no_text(connection, bin_id, store, body):
    capture = find_capture(connection, bin_id, store(body))
    assert capture.text is None
    assert capture.formatted_json is None


def test_request_of_another_url_cannot_be_read_or_deleted(connection, bin_id, store):
    capture_id = store(b"private")
    other_id = find_bin_to_view(connection, create_bin(connection, START), START).id
    assert find_capture(connection, other_id, capture_id) is None
    delete_capture(connection, other_id, capture_id)
    assert find_capture(connection, bin_id, capture_id)
    delete_capture(connection, bin_id, capture_id)
    assert find_capture(connection, bin_id, capture_id) is None
