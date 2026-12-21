import shutil
import subprocess
import sys

import pytest

from hookperch.captures import Capture
from hookperch.curl import build_curl_command

ORIGIN = "http://127.0.0.1:8000/"
BASH = None if sys.platform == "win32" else shutil.which("bash")


def build(body=b"", method="POST", target="/in/abc", headers=()):
    capture = Capture(method, target, list(headers), body, 1, 0)
    return build_curl_command(capture, ORIGIN)


def test_command_repeats_the_request():
    headers = [
        ("Host", "example.test"),
        ("Content-Length", "2"),
        ("X-Forwarded-For", "192.0.2.1"),
        ("User-Agent", "test"),
        ("Accept", "*/*"),
        ("Content-Type", "application/json"),
        ("X-Empty", ""),
    ]
    assert build(b"{}", headers=headers) == (
        "curl http://127.0.0.1:8000/in/abc \\\n  -X POST \\\n  -H 'User-Agent: test' \\\n"
        "  -H 'Accept: */*' \\\n  -H 'Content-Type: application/json' \\\n"
        "  -H 'X-Empty;' \\\n  --data-raw '{}'"
    )


def test_headers_added_by_curl_are_removed_when_absent():
    command = build(b"text")
    assert "-H User-Agent:" in command
    assert "-H Content-Type:" in command


def test_binary_body_has_no_command():
    assert build(b"\xff\x00") is None


def test_address_is_not_rewritten_by_curl():
    command = build(target="/in/abc/../x?list[]=1")
    assert "--globoff" in command
    assert "--path-as-is" in command


@pytest.mark.skipif(BASH is None, reason="needs a native bash")
@pytest.mark.parametrize(
    "body",
    [
        'it\'s $(touch hacked) `id` "$HOME" \\n',
        "line one\r\nit's \\ two\r\n",
        "@/etc/passwd\nsecond line",
        "é € 日本",
    ],
)
def test_shell_reads_the_body_without_running_it(body, tmp_path):
    command = build(body.encode(), headers=[("X-Test", "'; touch hacked; '")])
    script = tmp_path / "command.sh"
    script.write_bytes(
        b"curl() { for last; do :; done; printf '%s' \"$last\"; }\n" + command.encode()
    )
    result = subprocess.run([BASH, script.name], cwd=tmp_path, capture_output=True, check=True)
    assert result.stdout == body.encode()
    assert [path.name for path in tmp_path.iterdir()] == ["command.sh"]
