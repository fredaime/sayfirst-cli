# SPDX-License-Identifier: Apache-2.0
"""Article 13, seen from the commands: an answer in no generation this client asked in is no answer.

`ask`, `explain` and `instrument run` each meet the same far ends here: an
`allow` echoing a generation that is not an integer, an answer carrying an
admission code, an admission code spelled in another case, and a daemon of
0.3.3. Each is « could not ask » (exit 4) with the hint about the generation,
never an allow and never a refusal of the question; under `instrument run`
it is one message, with no traceback.
"""

from __future__ import annotations

import io
from pathlib import Path

import pytest
from canned_daemon import answering
from governed_programs import SPAWNING_APP, instrument, plant_spawn_pack
from sayfirst_contract_stub.stub import Stub
from sayfirst_contract_stub.stub_http import serve

from sayfirst_cli import exit_codes
from sayfirst_cli.main import main

HINT = "upgrade the daemon first"


def run(*argv: str) -> tuple[int, str, str]:
    out, err = io.StringIO(), io.StringIO()
    code = main(list(argv), out=out, err=err)
    return code, out.getvalue(), err.getvalue()


def _allow(echoed: object) -> dict[str, object]:
    answer: dict[str, object] = {
        "authority": "authoritative",
        "decision_ref": "decision-1",
        "scope": "local",
        "capability": "example.effect",
        "outcome": "allow",
        "reason": "policy_allows",
        "policy_version": None,
        "approval_ref": None,
        "decided_at": "2026-09-04T00:00:00+00:00",
        "correlation": None,
    }
    if echoed is not None:
        answer["contract_generation"] = echoed
    return answer


NOT_A_GENERATION = {
    "string-1": "1",
    "float-1": 1.0,
    "true": True,
    "string-99": "99",
    "absent": None,
}

COMMANDS = {
    "ask": ["ask", "--capability", "example.effect", "--scope", "local"],
    "explain": ["explain", "--scope", "local", "--decision", "decision-1"],
}


def _assert_could_not_ask(code: int, stdout: str, stderr: str) -> None:
    assert code == exit_codes.EXIT_COULD_NOT_ASK, (code, stdout, stderr)
    assert "could not ask: generation_unsupported: " in stderr, stderr
    assert HINT in stderr, stderr
    assert "outcome: allow" not in stdout


@pytest.mark.parametrize("echoed", NOT_A_GENERATION.values(), ids=NOT_A_GENERATION.keys())
@pytest.mark.parametrize("command", sorted(COMMANDS))
def test_an_allow_echoing_no_generation_is_could_not_ask(
    tmp_path: Path, command: str, echoed: object
) -> None:
    with answering(tmp_path / "d.sock", 200, _allow(echoed)) as socket_path:
        code, stdout, stderr = run(*COMMANDS[command], "--socket", str(socket_path))
    _assert_could_not_ask(code, stdout, stderr)


@pytest.mark.parametrize("command", sorted(COMMANDS))
def test_an_answer_carrying_an_admission_code_in_another_generation_is_not_one(
    tmp_path: Path, command: str
) -> None:
    answer = {**_allow(1), "code": "peer_not_admitted", "message": "x", "retryable": False}
    with answering(tmp_path / "d.sock", 200, answer) as socket_path:
        code, stdout, stderr = run(*COMMANDS[command], "--socket", str(socket_path))
    _assert_could_not_ask(code, stdout, stderr)


@pytest.mark.parametrize(
    "spelled", ["PEER_NOT_ADMITTED", "Peer_Not_Admitted", "peer_not_admitted "]
)
def test_an_admission_code_in_another_case_is_not_an_admission_refusal(
    tmp_path: Path, spelled: str
) -> None:
    refusal = {"contract_generation": 1, "code": spelled, "message": "x", "retryable": False}
    with answering(tmp_path / "d.sock", 403, refusal) as socket_path:
        code, stdout, stderr = run(*COMMANDS["ask"], "--socket", str(socket_path))
    _assert_could_not_ask(code, stdout, stderr)


#: What a daemon of 0.3.3 answers a request of generation 2.
OLDER = {
    "contract_generation": 1,
    "code": "generation_unsupported",
    "message": "contract_generation is not supported",
    "retryable": False,
}


def test_instrument_run_against_a_daemon_of_0_3_3_says_could_not_ask_as_ask_does(
    tmp_path: Path,
) -> None:
    tree = tmp_path / "tree"
    tree.mkdir()
    (tree / "app.py").write_text(SPAWNING_APP, encoding="utf-8")
    pack = plant_spawn_pack(tmp_path)
    with answering(tmp_path / "old.sock", 409, OLDER) as socket_path:
        asked = run(*COMMANDS["ask"], "--socket", str(socket_path))
        finished = instrument(
            "run", "--pack", str(pack), "--socket", str(socket_path), "--scope", "local",
            "--", "app.py", cwd=tree,
        )  # fmt: skip
    assert asked[0] == exit_codes.EXIT_COULD_NOT_ASK, asked
    assert finished.returncode == asked[0], (finished.stdout, finished.stderr)
    assert "Traceback" not in finished.stderr, finished.stderr
    assert "could not ask: generation_unsupported: " in finished.stderr, finished.stderr
    assert "carried the problem generation_unsupported" in finished.stderr
    assert HINT in finished.stderr
    assert "refused:" not in finished.stderr


@pytest.mark.parametrize("variable", ["SUDO_USER", "DOAS_USER"])
def test_a_privilege_tool_naming_a_control_character_is_refused_by_name(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, variable: str
) -> None:
    for name in ("SUDO_USER", "DOAS_USER", "SUDO_UID"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv(variable, "alice\x1b[2J")
    stub = Stub("allow")
    with serve(stub, tmp_path / "s.sock") as socket_path:
        code, stdout, stderr = run(*COMMANDS["ask"], "--socket", str(socket_path))
    assert code == exit_codes.EXIT_REFUSED, (stdout, stderr)
    assert "refused: request_malformed" in stderr
    assert "\x1b" not in stdout + stderr
    assert stub.decision_count == 0


def test_a_decision_reference_too_long_for_the_request_line_is_could_not_ask(
    tmp_path: Path,
) -> None:
    """The daemon refuses the line before it reads its generation: 414, in generation 1."""
    refusal = {
        "contract_generation": 1,
        "code": "request_malformed",
        "message": "the request line is longer than this daemon reads",
        "retryable": False,
    }
    with answering(tmp_path / "d.sock", 414, refusal) as socket_path:
        code, stdout, stderr = run(
            "explain", "--scope", "local", "--decision", "d" * 9000, "--socket", str(socket_path)
        )
    assert code == exit_codes.EXIT_COULD_NOT_ASK, (stdout, stderr)
    assert "carried the problem request_malformed" in stderr
