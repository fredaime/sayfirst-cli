# SPDX-License-Identifier: Apache-2.0
"""No byte that moves a terminal's cursor or reorders its text leaves a text rendering.

A value a daemon or a file supplies is data, and the contract (generation 1)
still lets the daemon carry any character in a `correlation` or a `reason`. So
the protection is this client's rendering: every such value passes through
`render.escape` before it is written in prose, and the JSON forms stay JSON.
"""

from __future__ import annotations

import io
import json
import re
from copy import deepcopy
from pathlib import Path

import pytest
from canned_daemon import answering_by_path
from documents import approval_record, decision_record
from replies import Replies, verified
from test_evidence_export_and_exports import bundle

from sayfirst_cli import reads, render
from sayfirst_cli.main import main

HOSTILE = "ok\x1b[2K\x1b[1Acapability: docs.read\rline\nnext\u202eevil\x9b31m\x00\x7f\u2028\ud800"

#: Anything that is neither printable nor the newline that ends a line.
DANGEROUS = re.compile(
    "[\x00-\x09\x0b-\x1f\x7f-\x9f\u2028\u2029\u061c\u200e\u200f\u202a-\u202e\u2066-\u2069\ud800-\udfff]"
)


def run(*argv: str) -> tuple[int, str, str]:
    out, err = io.StringIO(), io.StringIO()
    code = main(list(argv), out=out, err=err)
    return code, out.getvalue(), err.getvalue()


def assert_inert(*streams: str) -> None:
    for stream in streams:
        assert DANGEROUS.search(stream) is None, repr(stream)
        # A newline inside a value would forge a line: only the renderer's own remain.
        assert "\ncapability: docs.read" not in stream


def test_explain_escapes_every_member_of_the_record(tmp_path: Path) -> None:
    record = {**decision_record(), "correlation": HOSTILE, "reason": HOSTILE}
    with answering_by_path(tmp_path / "d.sock", {"/decisions/": (200, record)}) as address:
        code, stdout, stderr = run(
            "explain", "--scope", "team-ops", "--decision", "decision-1", "--socket", str(address)
        )
    assert code == 0
    assert "\\x1b[2K" in stdout and "\\u202e" in stdout
    assert_inert(stdout, stderr)


def test_approvals_show_escapes_the_reason_and_the_person(monkeypatch) -> None:
    record = approval_record(resolution_reason=HOSTILE, person=HOSTILE)
    http = Replies([(200, record)])
    monkeypatch.setattr(reads, "connect", lambda profile, **_: verified(profile, http))
    code, stdout, stderr = run(
        "approvals", "show", "--scope", "team-ops", "--socket", "d.sock", "--approval", "approval-1"
    )
    assert code == 0
    assert "\\x1b[2K" in stdout
    assert_inert(stdout, stderr)


def test_audit_file_escapes_what_a_hostile_bundle_says(tmp_path: Path) -> None:
    hostile = deepcopy(bundle())
    hostile["manifest_version"] = HOSTILE
    hostile["verification"] = {"condition": HOSTILE}
    path = tmp_path / "hostile.json"
    path.write_text(json.dumps(hostile), encoding="utf-8")
    code, stdout, stderr = run("evidence", "audit", "--file", str(path))
    assert code != 0 or stdout
    assert_inert(stdout, stderr)


def test_a_hostile_file_name_is_escaped_in_the_listing_and_in_errors(tmp_path: Path) -> None:
    (tmp_path / "a\x1b[2Kb\u202e.json").write_text("not json", encoding="utf-8")
    code, stdout, stderr = run("evidence", "exports", str(tmp_path))
    assert "\\x1b[2K" in stdout
    assert_inert(stdout, stderr)


def test_json_stays_faithful_and_valid(tmp_path: Path) -> None:
    record = {**decision_record(), "correlation": HOSTILE}
    with answering_by_path(tmp_path / "d.sock", {"/decisions/": (200, record)}) as address:
        _, stdout, _ = run(
            "explain",
            "--scope",
            "team-ops",
            "--decision",
            "decision-1",
            "--socket",
            str(address),
            "--json",
        )
    assert json.loads(stdout)["result"]["correlation"] == HOSTILE
    assert stdout.isascii()


@pytest.mark.parametrize(
    ("raw", "escaped"),
    [
        ("\x1b[31m", "\\x1b[31m"),
        ("a\tb\rc\nd", "a\\tb\\rc\\nd"),
        ("\x7f\x85", "\\x7f\\x85"),
        ("\u2028\u2029\u061c\u200e\u200f", "\\u2028\\u2029\\u061c\\u200e\\u200f"),
        ("\u202a\u202e\u2066\u2069", "\\u202a\\u202e\\u2066\\u2069"),
        ("\ud800", "\\ud800"),
        ("back\\slash", "back\\\\slash"),
        ("café 🙂 a b", "café 🙂 a b"),
        (None, "None"),
        (7, "7"),
    ],
)
def test_escape_is_visible_unambiguous_and_leaves_ordinary_text(raw: object, escaped: str) -> None:
    assert render.escape(raw) == escaped
