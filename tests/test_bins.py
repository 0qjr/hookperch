import pytest

from hookperch import bins
from hookperch.bins import (
    CustomResponse,
    InvalidResponse,
    TooManyBins,
    create_bin,
    delete_bin,
    find_bin_to_send,
    find_bin_to_view,
    read_response_form,
    save_response,
)
from tests.conftest import START

VALID_FORM = {"status": "201", "content_type": "application/json", "body": "{}", "delay": "10"}


def test_identifiers_are_long_and_different(connection):
    found = find_bin_to_view(connection, create_bin(connection, START), START)
    assert found.send_id != found.view_id
    assert min(len(found.send_id), len(found.view_id)) == 32


def test_each_identifier_opens_only_its_side(connection):
    found = find_bin_to_view(connection, create_bin(connection, START), START)
    assert find_bin_to_send(connection, found.send_id, START) == found
    assert find_bin_to_view(connection, found.send_id, START) is None
    assert find_bin_to_send(connection, found.view_id, START) is None


def test_url_stops_working_after_24_hours(connection):
    view_id = create_bin(connection, START)
    send_id = find_bin_to_view(connection, view_id, START).send_id
    assert find_bin_to_view(connection, view_id, START + 86399)
    assert find_bin_to_view(connection, view_id, START + 86400) is None
    assert find_bin_to_send(connection, send_id, START + 86400) is None


def test_number_of_active_urls_is_limited(connection, monkeypatch):
    monkeypatch.setattr(bins, "MAXIMUM_BINS", 1)
    create_bin(connection, START)
    with pytest.raises(TooManyBins):
        create_bin(connection, START)
    assert create_bin(connection, START + 86400)


def test_response_is_saved(connection):
    view_id = create_bin(connection, START)
    response = read_response_form(VALID_FORM)
    save_response(connection, find_bin_to_view(connection, view_id, START).id, response)
    assert find_bin_to_view(connection, view_id, START).response == CustomResponse(
        201, "application/json", "{}", 10
    )


@pytest.mark.parametrize(
    "change",
    [
        {"status": "199"},
        {"status": "600"},
        {"status": "abc"},
        {"delay": "11"},
        {"delay": "-1"},
        {"delay": "0.5"},
        {"content_type": "text/html"},
        {"body": "x" * 65537},
    ],
)
def test_invalid_response_is_refused(change):
    with pytest.raises(InvalidResponse):
        read_response_form({**VALID_FORM, **change})


def test_deleted_url_is_gone(connection):
    view_id = create_bin(connection, START)
    delete_bin(connection, find_bin_to_view(connection, view_id, START).id)
    assert find_bin_to_view(connection, view_id, START) is None
