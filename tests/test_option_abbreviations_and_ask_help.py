# SPDX-License-Identifier: Apache-2.0
"""Option abbreviations are refused everywhere; `ask --help` is a misuse."""

from __future__ import annotations

import argparse
import io

import pytest

from sayfirst_cli import ask, exit_codes
from sayfirst_cli.main import main


def _parsers(parser, found):
    found.append(parser)
    for action in parser._actions:
        if isinstance(action, argparse._SubParsersAction):
            for sub in action.choices.values():
                _parsers(sub, found)
    return found


@pytest.mark.parametrize(
    "module", ["ask", "trace", "explain", "approvals", "evidence", "packs_cmd", "main"]
)
def test_no_parser_accepts_an_abbreviation(module):
    import importlib

    parser = importlib.import_module(f"sayfirst_cli.{module}").build_parser()
    assert all(p.allow_abbrev is False for p in _parsers(parser, []))


def test_instrument_parsers_accept_no_abbreviation():
    from sayfirst_cli.instrument import commands

    parser = commands.build_parser()
    assert all(p.allow_abbrev is False for p in _parsers(parser, []))


def test_abbreviated_option_is_a_usage_error():
    with pytest.raises(SystemExit) as exit_:
        ask.build_parser().parse_args(["--cap", "files.delete"])
    assert exit_.value.code == exit_codes.EXIT_PARSER_USAGE


@pytest.mark.parametrize("argv", [["--help"], ["-h"], ["--capability", "files.delete", "--help"]])
def test_help_on_ask_exits_as_misuse(argv):
    out, err = io.StringIO(), io.StringIO()
    with pytest.raises(SystemExit) as exit_:
        main(["ask", *argv], out=out, err=err)
    assert exit_.value.code == exit_codes.EXIT_MISUSE
