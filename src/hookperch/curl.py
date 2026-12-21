import re
import shlex

from hookperch.captures import Capture

TRANSPORT_HEADERS = re.compile(
    r"host|content-length|connection|transfer-encoding|forwarded|via|x-forwarded-.*|x-real-ip"
    r"|x-railway-.*|x-request-start",
    re.IGNORECASE,
)
DEFAULT_HEADERS = ("User-Agent", "Accept")


def build_curl_command(capture: Capture, origin: str) -> str | None:
    if capture.text is None:
        return None
    address = origin.rstrip("/") + capture.target
    parts = [f"curl {shlex.quote(address)}", *list_address_options(address)]
    parts.append("--head" if capture.method == "HEAD" else f"-X {capture.method}")
    parts.extend(f"-H {shlex.quote(header)}" for header in list_headers(capture))
    if capture.text:
        parts.append(f"--data-raw {quote_body(capture.text)}")
    return " \\\n  ".join(parts)


def quote_body(text: str) -> str:
    if "\r" not in text:
        return shlex.quote(text)
    escaped = text.replace("\\", "\\\\").replace("'", "\\'")
    return "$'" + escaped.replace("\r", "\\r").replace("\n", "\\n") + "'"


def list_address_options(address: str) -> list[str]:
    options = []
    if re.search(r"[\[\]{}]", address):
        options.append("--globoff")
    if re.search(r"/\.\.?(/|\?|$)", address):
        options.append("--path-as-is")
    return options


def list_headers(capture: Capture) -> list[str]:
    kept = [
        (name, value) for name, value in capture.headers if not TRANSPORT_HEADERS.fullmatch(name)
    ]
    present = {name.lower() for name, _ in kept}
    added_by_curl = [*DEFAULT_HEADERS, *(["Content-Type"] if capture.text else [])]
    return [
        *(f"{name}: {value}" if value else f"{name};" for name, value in kept),
        *(f"{name}:" for name in added_by_curl if name.lower() not in present),
    ]
