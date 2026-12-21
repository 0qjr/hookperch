import json

import pytest

from hookperch.formatting import format_json


def test_json_is_indented():
    text = r'{"a":[1,{"b":"x, \"y\": {"}],"empty":{},"none":[]}'
    assert format_json(text) == json.dumps(json.loads(text), indent=2)


def test_numbers_and_repeated_keys_are_not_changed():
    formatted = format_json('{"id":12345678901234567890.10,"id":1e400}')
    assert formatted == '{\n  "id": 12345678901234567890.10,\n  "id": 1e400\n}'


@pytest.mark.parametrize("text", ["hello", "{", "a=1&b=2", "[" * 100_000])
def test_other_texts_are_not_json(text):
    assert format_json(text) is None


def test_json_that_would_grow_too_much_is_left_raw():
    assert format_json("[" * 100 + ",".join("1" * 100_000) + "]" * 100) is None
