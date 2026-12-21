import json
import re
from collections.abc import Iterator

SYMBOL = re.compile(r'"(?:\\.|[^"\\])*"|[{}\[\],:]|[^\s{}\[\],:"]+')
MAXIMUM_FORMATTED_LENGTH = 1024 * 1024
INDENTATION = "  "


def format_json(text: str) -> str | None:
    try:
        json.loads(text)
    except (ValueError, RecursionError):
        return None
    pieces = []
    length = 0
    for piece in indent_symbols(SYMBOL.findall(text)):
        pieces.append(piece)
        length += len(piece)
        if length > MAXIMUM_FORMATTED_LENGTH:
            return None
    return "".join(pieces)


def indent_symbols(symbols: list[str]) -> Iterator[str]:
    depth = 0
    previous = ""
    for symbol in symbols:
        closes = symbol in ("}", "]")
        depth -= closes
        is_empty_container = closes and previous in ("{", "[")
        starts_line = previous in ("{", "[", ",") or closes
        if starts_line and not is_empty_container:
            yield "\n" + INDENTATION * depth
        yield ": " if symbol == ":" else symbol
        depth += symbol in ("{", "[")
        previous = symbol
