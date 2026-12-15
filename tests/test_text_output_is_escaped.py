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
import sys
from copy import deepcopy
from pathlib import Path

import pytest
from canned_daemon import answering_by_path
from documents import approval_record, decision_record
from replies import Replies, verified
from sayfirst_contract.generation import CONTRACT_GENERATION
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


# -- keys, the boundary's outcomes, and what is deliberately left as written ---------------


HOSTILE_KEY = "zz\x1b[3A\x1b[2K\rcapability: docs.read\x1b[3B\r\u202e\U000e0041"


@pytest.mark.parametrize("verb", ["explain", "trace"])
def test_a_member_name_the_daemon_invents_is_escaped(tmp_path: Path, verb: str) -> None:
    from documents import chain_page

    record = {**decision_record(), HOSTILE_KEY: "x"}
    routes = {"/decisions/": (200, record), "/scopes/": (200, chain_page(found=True))}
    with answering_by_path(tmp_path / "d.sock", routes) as address:
        code, stdout, stderr = run(
            verb, "--scope", "team-ops", "--decision", "decision-1", "--socket", str(address)
        )
    assert code == 0
    assert "zz\\x1b[3A\\x1b[2K\\rcapability: docs.read" in stdout
    assert_inert(stdout, stderr)


def _refused_run(
    tmp_path: Path,
    status: int,
    document: dict[str, object],
    *,
    app: str | None = None,
    extra: tuple[str, ...] = (),
    files: dict[str, str] | None = None,
) -> tuple[int, str]:
    from canned_daemon import answering
    from governed_programs import SPAWNING_APP, instrument, plant_spawn_pack

    tree = tmp_path / "tree"
    tree.mkdir()
    (tree / "app.py").write_text(app or SPAWNING_APP, encoding="utf-8")
    for name, text in (files or {}).items():
        (tree / name).write_text(text, encoding="utf-8")
    pack = plant_spawn_pack(tmp_path)
    with answering(tmp_path / "d.sock", status, document) as address:
        finished = instrument(
            "run", "--pack", str(pack), "--socket", str(address), "--scope", "local",
            *extra, "--", "app.py", cwd=tree,
        )  # fmt: skip
    return finished.returncode, finished.stderr


def test_a_refusal_raised_into_the_program_is_escaped_and_keeps_its_code(tmp_path: Path) -> None:
    problem = {
        "contract_generation": CONTRACT_GENERATION,
        "code": "request_malformed",
        "message": f"bad{HOSTILE}",
        "retryable": False,
    }
    code, stderr = _refused_run(tmp_path, 400, problem)
    assert code == 3
    assert "Traceback (most recent call last):" in stderr
    assert "request_malformed" in stderr
    assert_inert(stderr)


def test_a_denial_raised_into_the_program_is_escaped_and_keeps_its_code(tmp_path: Path) -> None:
    record = {
        **decision_record(),
        "capability": "process.spawn",
        "scope": "local",
        "decision_ref": f"d{HOSTILE}",
    }
    code, stderr = _refused_run(tmp_path, 200, record)
    assert code == 1
    assert "Denied" in stderr
    assert_inert(stderr)


def test_the_tag_block_and_the_invisible_marks_are_escaped_and_the_joiners_are_not() -> None:
    assert render.escape("\U000e0041\u200b\u2060\ufeff\ufff9\ufffb") == (
        "\\U000e0041\\u200b\\u2060\\ufeff\\ufff9\\ufffb"
    )
    assert render.escape("\u200c\u200d") == "\u200c\u200d"
    assert render.escape("C:\\data", backslash=False) == "C:\\data"


def test_the_programs_own_exit_message_is_relayed_as_it_was_written(tmp_path: Path) -> None:
    from governed_programs import instrument, plant_spawn_pack

    tree = tmp_path / "tree"
    tree.mkdir()
    (tree / "app.py").write_text('raise SystemExit("one\\ttwo\\nC:\\\\data")\n', encoding="utf-8")
    finished = instrument(
        "run", "--pack", str(plant_spawn_pack(tmp_path)), "--socket",
        str(tmp_path / "absent.sock"), "--scope", "local", "--", "app.py", cwd=tree,
    )  # fmt: skip
    assert finished.returncode == 1
    assert finished.stderr == "one\ttwo\nC:\\data\n"


# -- every place the interpreter prints an unhandled refusal ------------------------------

HOSTILE_PROBLEM = {
    "contract_generation": CONTRACT_GENERATION,
    "code": "request_malformed",
    "message": f"bad{HOSTILE}",
    "retryable": False,
}

THREAD_APP = """\
import subprocess, threading
t = threading.Thread(target=subprocess.run, args=(["true"],))
t.start(); t.join()
print("main thread done")
"""

CHILD_APP = """\
import os, sys
os.system(f"{sys.executable} child.py")
"""

OWN_HOOK_APP = """\
import sys, subprocess
def hook(t, v, tb):
    sys.stderr.write(f"PROGRAM HOOK CALLED: {t.__name__}\\n")
sys.excepthook = hook
subprocess.run(["true"])
"""


def test_a_refusal_in_a_thread_of_the_program_is_escaped(tmp_path: Path) -> None:
    code, stderr = _refused_run(tmp_path, 400, HOSTILE_PROBLEM, app=THREAD_APP)
    assert "Exception in thread" in stderr
    assert "request_malformed" in stderr
    assert_inert(stderr)


def test_a_refusal_in_a_followed_child_is_escaped(tmp_path: Path) -> None:
    child = "import subprocess\nsubprocess.run(['true'])\n"
    code, stderr = _refused_run(
        tmp_path,
        400,
        HOSTILE_PROBLEM,
        app=CHILD_APP,
        extra=("--follow-children",),
        files={"child.py": child},
    )
    assert "request_malformed" in stderr
    assert_inert(stderr)


def test_the_programs_own_excepthook_still_sees_a_refusal(tmp_path: Path) -> None:
    problem = {**HOSTILE_PROBLEM, "message": "plain message"}
    code, stderr = _refused_run(tmp_path, 400, problem, app=OWN_HOOK_APP)
    assert code == 3
    assert "PROGRAM HOOK CALLED: AskRefused\n" in stderr


def test_the_escaped_trace_keeps_the_chain_the_notes_and_the_current_stderr(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from sayfirst_boundary import CouldNotAsk

    from sayfirst_cli.instrument import display

    try:
        try:
            raise ValueError(f"inner{HOSTILE}")
        except ValueError as error:
            raise CouldNotAsk(detail=f"outer{HOSTILE}", retryable=None) from error
    except CouldNotAsk as caught:
        outcome = caught
    outcome.add_note(f"note{HOSTILE}")
    written = display.formatted(type(outcome), outcome, outcome.__traceback__)
    assert_inert(written)
    assert "The above exception was the direct cause of the following exception:" in written
    assert "ValueError: inner" in written
    assert "CouldNotAsk" in written and "note" in written
    assert "\\x1b[2K" in written

    sink = io.StringIO()
    monkeypatch.setattr("sys.stderr", sink)
    monkeypatch.setattr("sys.excepthook", sys.__excepthook__)
    display.install()
    sys.excepthook(type(outcome), outcome, outcome.__traceback__)
    assert sink.getvalue() == written


ORDINARY_APP = """\
import sys, threading
if len(sys.argv) > 1:
    from sayfirst_cli.instrument import display
    display.install()
def boom():
    raise ValueError("plain \\u202e text\\nsecond line")
t = threading.Thread(target=boom, name="worker")
t.start(); t.join()
boom()
"""


def test_an_ordinary_exception_is_rendered_exactly_as_the_interpreter_does(tmp_path: Path) -> None:
    import subprocess

    script = tmp_path / "ordinary.py"
    script.write_text(ORDINARY_APP, encoding="utf-8")

    def stderr_of(*argv: str) -> str:
        return subprocess.run(
            [sys.executable, str(script), *argv], capture_output=True, text=True, check=False
        ).stderr

    plain = stderr_of()
    assert "Exception in thread worker" in plain and "ValueError" in plain
    assert stderr_of("with-display") == plain


# -- exceptions that wrap a refusal, hooks the interpreter has besides the two ---------------

WRAPPING_APPS = {
    "p1_finally": (
        'import subprocess\ntry:\n    subprocess.run(["true"])\n'
        'finally:\n    raise KeyError("cleanup failed")\n'
    ),
    "p2_from": (
        'import subprocess\ntry:\n    subprocess.run(["true"])\nexcept Exception as e:\n'
        '    raise RuntimeError("deploy step failed") from e\n'
    ),
    "p3_taskgroup": (
        "import asyncio, subprocess\nasync def main():\n"
        "    async with asyncio.TaskGroup() as tg:\n"
        '        tg.create_task(asyncio.to_thread(subprocess.run, ["true"]))\n'
        "asyncio.run(main())\n"
    ),
    "p4_atexit": 'import atexit, subprocess\natexit.register(subprocess.run, ["true"])\n',
    "p5_del": (
        "import subprocess, gc\nclass Tmp:\n    def __del__(self):\n"
        '        subprocess.run(["true"])\n'
        "t = Tmp(); del t; gc.collect()\n"
    ),
    "p5b_finalize": (
        "import subprocess, weakref\nclass Tmp: pass\nt = Tmp()\n"
        'weakref.finalize(t, subprocess.run, ["true"]); del t\n'
    ),
    "p10_group_plain": (
        'import subprocess\ntry:\n    subprocess.run(["true"])\nexcept Exception as e:\n'
        '    raise ExceptionGroup("several failures", [e])\n'
    ),
}


@pytest.mark.parametrize("name", sorted(WRAPPING_APPS))
def test_a_refusal_is_inert_whatever_wraps_it_or_prints_it(tmp_path: Path, name: str) -> None:
    code, stderr = _refused_run(tmp_path, 400, HOSTILE_PROBLEM, app=WRAPPING_APPS[name])
    assert "request_malformed" in stderr, stderr
    assert_inert(stderr)


def test_a_hook_a_site_installed_is_wrapped_not_overwritten(tmp_path: Path) -> None:
    site = tmp_path / "sitedir"
    site.mkdir()
    (site / "sitecustomize.py").write_text(
        "import sys\n\ndef site_hook(t, v, tb):\n    sys.__excepthook__(t, v, tb)\n\n"
        "sys.excepthook = site_hook\n",
        encoding="utf-8",
    )
    import os

    from canned_daemon import answering
    from governed_programs import instrument, plant_spawn_pack

    tree = tmp_path / "tree"
    tree.mkdir()
    (tree / "app.py").write_text(CHILD_APP, encoding="utf-8")
    (tree / "child.py").write_text(
        "import subprocess\nsubprocess.run(['true'])\n", encoding="utf-8"
    )
    with answering(tmp_path / "d.sock", 400, HOSTILE_PROBLEM) as address:
        finished = instrument(
            "run", "--pack", str(plant_spawn_pack(tmp_path)), "--follow-children",
            "--socket", str(address), "--scope", "local", "--", "app.py",
            cwd=tree, env={**os.environ, "PYTHONPATH": str(site)},
        )  # fmt: skip
    assert "request_malformed" in finished.stderr
    assert_inert(finished.stderr)


ORDINARY_WRAPPED_APP = """\\
import sys, threading
if len(sys.argv) > 1:
    from sayfirst_cli.instrument import display
    display.install()
def chained():
    try:
        try:
            raise ValueError("inner \\\\u202e")
        except ValueError as e:
            raise RuntimeError("outer") from e
    finally:
        pass
class Unraisable:
    def __del__(self):
        raise KeyError("in a finalizer")
Unraisable()
t = threading.Thread(target=chained, name="w"); t.start(); t.join()
try:
    raise ExceptionGroup("several", [ValueError("a"), KeyError("b")])
except ExceptionGroup:
    pass
import atexit
atexit.register(lambda: 1 / 0)
chained()
"""


def test_an_ordinary_chain_and_group_are_rendered_exactly_as_the_interpreter_does(
    tmp_path: Path,
) -> None:
    import subprocess

    script = tmp_path / "ordinary_wrapped.py"
    script.write_text(ORDINARY_WRAPPED_APP, encoding="utf-8")

    def stderr_of(*argv: str) -> str:
        return subprocess.run(
            [sys.executable, str(script), *argv], capture_output=True, text=True, check=False
        ).stderr

    def unaddressed(text: str) -> str:
        return re.sub(r"0x[0-9a-f]+", "0x", text)

    plain = stderr_of()
    assert "RuntimeError: outer" in plain and "Exception ignored" in plain
    assert "ZeroDivisionError" in plain
    assert unaddressed(stderr_of("with-display")) == unaddressed(plain)


def test_an_ordinary_group_is_rendered_exactly_as_the_interpreter_does(tmp_path: Path) -> None:
    import subprocess

    script = tmp_path / "group.py"
    script.write_text(
        "import sys\nif len(sys.argv) > 1:\n"
        "    from sayfirst_cli.instrument import display\n    display.install()\n"
        'raise ExceptionGroup("s", [ValueError("a"), ExceptionGroup("n", [KeyError("b")])])\n',
        encoding="utf-8",
    )

    def stderr_of(*argv: str) -> str:
        return subprocess.run(
            [sys.executable, str(script), *argv], capture_output=True, text=True, check=False
        ).stderr

    plain = stderr_of()
    assert "ExceptionGroup: s" in plain
    assert stderr_of("with-display") == plain
