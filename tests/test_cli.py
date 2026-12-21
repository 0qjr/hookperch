import pytest

from hookperch import __version__
from hookperch.cli import main
from hookperch.server import is_reloader_parent


def test_version(capsys):
    with pytest.raises(SystemExit) as exit_info:
        main(["--version"])
    assert exit_info.value.code == 0
    assert __version__ in capsys.readouterr().out


@pytest.mark.parametrize(
    ("language", "text"), [("en", "temporary URLs"), ("fr", "URL temporaires")]
)
def test_help_follows_the_language(capsys, language, text):
    with pytest.raises(SystemExit):
        main(["--lang", language, "--help"])
    assert text in capsys.readouterr().out


def test_invalid_configuration_is_explained(monkeypatch):
    monkeypatch.setenv("HOOKPERCH_PROXY_COUNT", "many")
    with pytest.raises(SystemExit) as exit_info:
        main(["--lang", "en"])
    assert "HOOKPERCH_PROXY_COUNT must be a whole number" in str(exit_info.value)


def test_unusable_database_is_explained(monkeypatch, tmp_path):
    monkeypatch.setenv("HOOKPERCH_DATABASE", str(tmp_path))
    with pytest.raises(SystemExit) as exit_info:
        main(["--lang", "en"])
    assert "cannot be opened" in str(exit_info.value)


def test_reloader_starts_the_cleaning_once():
    assert is_reloader_parent(True, {})
    assert not is_reloader_parent(True, {"WERKZEUG_RUN_MAIN": "true"})
    assert not is_reloader_parent(False, {})
