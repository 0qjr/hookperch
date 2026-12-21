import re
import sqlite3
from concurrent.futures import ThreadPoolExecutor

import pytest

from hookperch.views import receive

LIMIT = 256 * 1024


def count_requests(client, view):
    return len(re.findall(r'<a [^>]*data-request="', client.get(view).text))


@pytest.mark.parametrize("method", receive.METHODS)
def test_every_method_is_recorded(client, addresses, method):
    send, view = addresses
    response = client.open(send, method=method)
    assert response.status_code == 200
    assert f">{method}</span>" in client.get(view).text


@pytest.mark.parametrize("suffix", ["", "/", "//double", "/a/b?x=1", "/%2e%2e/caf%C3%A9", "/a%2Fb"])
def test_any_path_is_recorded_as_sent(client, addresses, suffix):
    send, view = addresses
    raw = send + suffix
    response = client.post(send + suffix, environ_overrides={"RAW_URI": raw})
    assert response.status_code == 200
    assert f'<span class="target">{raw}</span>' in client.get(view).text


def test_address_with_an_origin_is_reduced_to_its_path(client, addresses):
    send, view = addresses
    client.post(send, environ_overrides={"RAW_URI": f"http://[bad{send}?next=http://a.test/"})
    assert f'<span class="target">{send}?next=http://a.test/</span>' in client.get(view).text


def test_request_over_256_kilobytes_is_refused_and_not_kept(client, addresses):
    send, view = addresses
    assert client.post(send, data=b"x" * (LIMIT + 1)).status_code == 413
    assert client.post(send, data=b"x" * LIMIT).status_code == 413
    assert client.post(send, data=b"x" * (LIMIT - 1000)).status_code == 200
    assert count_requests(client, view) == 1


def test_rate_is_limited_for_each_address(make_app):
    client = make_app(requests_per_minute=2).test_client()
    send = "/in/unknown"
    assert [client.post(send).status_code for _ in range(3)] == [404, 404, 429]
    assert client.post(send).headers["Retry-After"] == "60"
    assert client.post(send, environ_base={"REMOTE_ADDR": "192.0.2.9"}).status_code == 404


def test_visitor_address_comes_from_the_trusted_proxy_only(make_app):
    forged = [{"X-Forwarded-For": f"192.0.2.{index}"} for index in range(2)]
    direct = make_app(requests_per_minute=1).test_client()
    assert [direct.post("/in/x", headers=item).status_code for item in forged] == [404, 429]
    proxied = make_app(requests_per_minute=1, proxy_count=1).test_client()
    assert [proxied.post("/in/x", headers=item).status_code for item in forged] == [404, 404]


def test_custom_response_is_sent(client, addresses):
    send, view = addresses
    form = {"status": "418", "content_type": "application/json", "body": '{"a": "é"}', "delay": "0"}
    assert client.post(f"{view}/response", data=form).status_code == 303
    response = client.post(send)
    assert response.status_code == 418
    assert response.json == {"a": "é"}
    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert response.content_type.startswith("application/json")
    assert "sandbox" in response.headers["Content-Security-Policy"]


@pytest.mark.parametrize("status", ["204", "304"])
def test_statuses_without_body_send_none(client, addresses, status):
    send, view = addresses
    form = {"status": status, "content_type": "text/plain", "body": "text", "delay": "0"}
    client.post(f"{view}/response", data=form)
    assert client.post(send).data == b""


def test_delay_is_skipped_when_too_many_responses_wait(app, client, addresses, monkeypatch):
    send, view = addresses
    waits = []
    monkeypatch.setattr(receive.time, "sleep", waits.append)
    form = {"status": "200", "content_type": "text/plain", "body": "", "delay": "10"}
    client.post(f"{view}/response", data=form)
    client.post(send)
    assert waits == [10]
    slots = app.extensions["hookperch"].delayed_responses
    while slots.acquire(blocking=False):
        pass
    client.post(send)
    assert waits == [10]


def test_url_deleted_during_reception_is_reported_missing(client, addresses, monkeypatch):
    def fail(*arguments):
        raise sqlite3.IntegrityError

    monkeypatch.setattr(receive, "save_capture", fail)
    assert client.post(addresses[0]).status_code == 404


def test_simultaneous_requests_are_all_kept(app, addresses):
    send, view = addresses

    def post(index):
        return app.test_client().post(send, data=str(index)).status_code

    with ThreadPoolExecutor(20) as pool:
        assert set(pool.map(post, range(60))) == {200}
    assert count_requests(app.test_client(), view) == 60
