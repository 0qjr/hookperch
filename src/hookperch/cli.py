import argparse
import os
import sys
from collections.abc import Sequence

from hookperch import __version__
from hookperch.server import run_local_server
from hookperch.translation import LANGUAGES, detect_system_language, translate


def select_language(arguments: Sequence[str]) -> str:
    parser = argparse.ArgumentParser(add_help=False, exit_on_error=False)
    parser.add_argument("--lang")
    known, _ = parser.parse_known_args(arguments)
    candidates = (known.lang, os.environ.get("HOOKPERCH_LANGUAGE"))
    chosen = next((language for language in candidates if language in LANGUAGES), None)
    return chosen or detect_system_language()


def build_parser(language: str) -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="hookperch", description=translate(language, "cli_description")
    )
    parser.add_argument("--host", default="127.0.0.1", help=translate(language, "cli_host_help"))
    parser.add_argument("--port", type=int, default=8000, help=translate(language, "cli_port_help"))
    parser.add_argument("--debug", action="store_true", help=translate(language, "cli_debug_help"))
    parser.add_argument("--lang", choices=LANGUAGES, help=translate(language, "cli_lang_help"))
    parser.add_argument("--version", action="version", version=f"hookperch {__version__}")
    return parser


def main(arguments: Sequence[str] | None = None) -> int:
    given = sys.argv[1:] if arguments is None else arguments
    language = select_language(given)
    options = build_parser(language).parse_args(given)
    run_local_server(language, options.host, options.port, options.debug)
    return 0
