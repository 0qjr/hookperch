import re

from hookperch.translation import detect_system_language, load_messages


def find_placeholders(message):
    return set(re.findall(r"{(\w+)}", message))


def test_both_languages_have_the_same_messages():
    english, french = load_messages("en"), load_messages("fr")
    assert english.keys() == french.keys()
    for key, message in english.items():
        assert find_placeholders(message) == find_placeholders(french[key]), key


def test_system_language_is_detected():
    assert detect_system_language({"LANG": "fr_CA.UTF-8"}) == "fr"
    assert detect_system_language({"LANG": "de_DE.UTF-8"}) == "en"
