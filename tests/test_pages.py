import re

import pytest

SCRIPT = "<script>alert(1)</script>"


def test_the_two_identifiers_are_separated(client, addresses):
    send, view = addresses
    send_id, view_id = send.removeprefix("/in/"), view.removeprefix("/view/")
    client.post(send, data="private")
    for path in ("", "/events", "/requests/1/body"):
        assert client.get(f"/view/{send_id}{path}").status_code == 404
    for path in ("/response", "/delete", "/requests/1/delete"):
        assert client.post(f"/view/{send_id}{path}").status_code == 404
    assert client.post(f"/in/{view_id}").status_code == 404
    response = client.post(send)
    assert view_id not in response.text + str(response.headers)


def test_received_html_is_shown_as_text(client, addresses):
    send, view = addresses
    client.post(
        f"{send}/{SCRIPT}?{SCRIPT}={SCRIPT}",
        data=f'{{"a": "{SCRIPT}</pre>"}}',
        headers={"X-Html": SCRIPT},
        environ_overrides={"RAW_URI": f"{send}/{SCRIPT}?{SCRIPT}={SCRIPT}"},
    )
    page = client.get(view).text
    assert "<script>alert" not in page
    assert "</pre>&#34;" not in page
    assert page.count("&lt;script&gt;alert(1)&lt;/script&gt;") >= 7


def test_custom_response_is_escaped_in_the_form(client, addresses):
    _, view = addresses
    body = f"</textarea>{SCRIPT}"
    form = {"status": "200", "content_type": "text/plain", "body": body, "delay": "0"}
    client.post(f"{view}/response", data=form)
    assert "<script>alert" not in client.get(view).text


def test_invalid_response_is_explained_and_keeps_the_typed_text(client, addresses):
    _, view = addresses
    form = {"status": "999", "content_type": "text/plain", "body": "typed", "delay": "0"}
    response = client.post(f"{view}/response", data=form)
    assert response.status_code == 400
    assert "between 200 and 599" in response.text
    assert "typed</textarea>" in response.text
    assert f'href="{view}?lang=fr"' in response.text


def test_json_and_raw_body_are_both_available(client, addresses):
    send, view = addresses
    client.post(send, data=b'{"a":1}')
    page = client.get(view).text
    assert "{\n  &#34;a&#34;: 1\n}</pre>" in page
    assert "{&#34;a&#34;:1}</pre>" in page


def test_body_is_downloaded_as_an_inert_file(client, addresses):
    send, view = addresses
    client.post(send, data=b"\x00<script>", content_type="text/html")
    capture_id = re.search(r'data-request="(\d+)"', client.get(view).text)[1]
    response = client.get(f"{view}/requests/{capture_id}/body")
    assert response.data == b"\x00<script>"
    assert response.content_type == "application/octet-stream"
    assert response.headers["Content-Disposition"].startswith("attachment")


def test_one_request_then_the_whole_url_are_deleted(client, addresses):
    send, view = addresses
    client.post(send, data="first")
    client.post(send, data="second")
    capture_id = re.search(r'data-request="(\d+)"', client.get(view).text)[1]
    client.post(f"{view}/requests/{capture_id}/delete")
    page = client.get(view).text
    assert "second</pre>" not in page
    assert "first</pre>" in page
    client.post(f"{view}/delete")
    assert client.get(view).status_code == 404
    assert client.post(send).status_code == 404


def test_forms_sent_from_another_site_are_refused(client, addresses):
    _, view = addresses
    headers = {"Sec-Fetch-Site": "cross-site"}
    assert client.post("/", headers=headers).status_code == 403
    assert client.post(f"{view}/delete", headers=headers).status_code == 403
    assert client.get(view).status_code == 200


def test_number_of_created_urls_is_limited(make_app):
    client = make_app(urls_per_hour=1).test_client()
    assert client.post("/").status_code == 303
    assert client.post("/").status_code == 429


@pytest.mark.parametrize(
    ("language", "text"), [("en", "Use test data only"), ("fr", "données de test")]
)
def test_pages_exist_in_both_languages(client, addresses, language, text):
    for path in ("/", addresses[1], "/missing"):
        page = client.get(path, headers={"Accept-Language": language}).text
        assert text in page


def test_chosen_language_and_theme_are_remembered(client):
    client.get("/?lang=fr&theme=dark")
    assert '<html lang="fr" data-theme="dark">' in client.get("/").text


def test_received_parameters_do_not_change_preferences(client, addresses):
    assert "Set-Cookie" not in client.get(f"{addresses[0]}?lang=fr").headers


def test_pages_are_protected(client):
    response = client.get("/")
    assert "default-src 'none'" in response.headers["Content-Security-Policy"]
    assert response.headers["Cache-Control"] == "no-store"
    assert response.headers["Referrer-Policy"] == "no-referrer"


def test_page_is_told_about_a_new_request(client, addresses):
    send, view = addresses
    events = client.get(f"{view}/events", buffered=False)
    assert events.content_type.startswith("text/event-stream")
    stream = iter(events.response)
    next(stream)
    client.post(send)
    assert "event: change" in str(next(stream))
    events.close()


def test_closed_page_frees_its_place(app, client, addresses):
    for _ in range(8):
        response = client.get(f"{addresses[1]}/events")
        assert response.status_code == 200
        response.close()
    assert not app.extensions["hookperch"].live_updates.subscribers


def test_health_check_answers(client):
    assert client.get("/healthz").text == "ok"


def test_displayed_address_and_paths_are_short(client, addresses):
    send, view = addresses
    assert f'<code id="send-url">http://localhost{send}</code>' in client.get(view).text
    client.post(f"{send}/github")
    assert '<span class="path">/github</span>' in client.get(view).text
