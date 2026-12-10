# SPDX-License-Identifier: Apache-2.0
"""This client speaks contract generation 2, and only it (article 13).

Generation 2 refuses invisible characters in `--correlation` and `--reason`,
so a request carrying one is refused by name and nothing is recorded. A
daemon of an earlier release does not serve generation 2; this client says
so and does not fall back to generation 1. A bundle exported under
generation 1 still verifies offline.
"""

from __future__ import annotations

import io
import json
from copy import deepcopy
from pathlib import Path

import pytest
from canned_daemon import answering
from sayfirst_contract.artifacts import load_json
from sayfirst_contract.evidence import manifest_hash, verify_export
from sayfirst_contract.generation import CONTRACT_GENERATION, SUPPORTED_GENERATIONS
from sayfirst_contract_stub.stub import Stub
from sayfirst_contract_stub.stub_http import serve

from sayfirst_cli import exit_codes
from sayfirst_cli.evidence import exit_for
from sayfirst_cli.main import main

MARK = "QZXV"
HOSTILE = (
    "\x1b[31m",
    "\x9b31m",
    "\t",
    "\r",
    "\n",
    "\x7f",
    "\u061c",
    "\u200e",
    "\u202e",
    "\u2066",
    "\u2028",
    "\u2029",
)


def run(*argv: str) -> tuple[int, str, str]:
    out, err = io.StringIO(), io.StringIO()
    code = main(list(argv), out=out, err=err)
    return code, out.getvalue(), err.getvalue()


def test_this_client_speaks_generation_two() -> None:
    assert CONTRACT_GENERATION == 2
    assert SUPPORTED_GENERATIONS == (2, 1)


@pytest.mark.parametrize("character", HOSTILE, ids=lambda item: f"U+{ord(item[0]):04X}")
def test_a_hostile_correlation_is_refused_by_name(tmp_path: Path, character: str) -> None:
    stub = Stub("allow")
    with serve(stub, tmp_path / "s.sock") as socket_path:
        code, stdout, stderr = run(
            "ask",
            "--capability",
            "example.effect",
            "--scope",
            "local",
            "--socket",
            str(socket_path),
            "--correlation",
            MARK + character + MARK,
        )
    assert code == exit_codes.EXIT_REFUSED, (stdout, stderr)
    assert "refused: request_malformed" in stderr
    assert MARK not in stdout + stderr
    assert stub.decision_count == 0


@pytest.mark.parametrize("character", HOSTILE, ids=lambda item: f"U+{ord(item[0]):04X}")
def test_a_hostile_reason_is_refused_by_name(tmp_path: Path, character: str) -> None:
    stub = Stub("review_approve")
    with serve(stub, tmp_path / "s.sock") as socket_path:
        code, stdout, _ = run(
            "ask",
            "--capability",
            "example.effect",
            "--scope",
            "local",
            "--socket",
            str(socket_path),
            "--json",
        )
        assert code == exit_codes.EXIT_SUSPEND, stdout
        reference = json.loads(stdout)["result"]["approval_ref"]
        code, stdout, stderr = run(
            "approvals",
            "approve",
            "--scope",
            "local",
            "--socket",
            str(socket_path),
            "--approval",
            reference,
            "--reason",
            MARK + character + MARK,
        )
    assert code == exit_codes.EXIT_REFUSED, (stdout, stderr)
    assert "refused: request_malformed" in stderr
    assert MARK not in stdout + stderr
    kept = stub.read_approval("local", reference)
    assert kept.value.state.value == "pending"  # type: ignore[union-attr]
    assert kept.value.resolution_reason is None  # type: ignore[union-attr]


def test_a_daemon_of_an_earlier_release_is_named_and_never_asked_in_another_generation(
    tmp_path: Path,
) -> None:
    """A daemon of 0.3.3 answers a request of generation 2 as generation 1 publishes."""
    refusal = {
        "contract_generation": 1,
        "code": "generation_unsupported",
        "message": "contract_generation is not supported",
        "retryable": False,
    }
    with answering(tmp_path / "old.sock", 409, refusal) as socket_path:
        code, stdout, stderr = run(
            "ask", "--capability", "example.effect", "--socket", str(socket_path)
        )
    assert code == exit_codes.EXIT_COULD_NOT_ASK, (stdout, stderr)
    assert "generation_unsupported" in stderr
    assert "upgrade the daemon first" in stderr
    assert "refused this request before reading which generation it speaks" in stderr
    assert "carried the problem generation_unsupported" in stderr
    assert stdout == ""


ADMISSION = {
    "peer_not_admitted": (403, exit_codes.EXIT_REFUSED, "refused"),
    "peer_uid_unmapped": (403, exit_codes.EXIT_REFUSED, "refused"),
    "peer_credential_unavailable": (503, exit_codes.EXIT_COULD_NOT_ASK, "could not ask"),
    "principal_groups_unavailable": (503, exit_codes.EXIT_COULD_NOT_ASK, "could not ask"),
}


@pytest.mark.parametrize("generation", [1, 2])
@pytest.mark.parametrize("code", sorted(ADMISSION))
def test_an_admission_refusal_is_told_by_its_own_reason_in_any_served_generation(
    tmp_path: Path, code: str, generation: int
) -> None:
    """A daemon refuses an unadmitted peer before reading which generation it speaks,
    so the refusal comes in the oldest generation it serves; it is still reported
    as what it is, with the exit a daemon of the earlier release gave it."""
    status, exit_code, kind = ADMISSION[code]
    refusal = {
        "contract_generation": generation,
        "code": code,
        "message": "the reason the daemon gave",
        "retryable": False,
    }
    with answering(tmp_path / "d.sock", status, refusal) as socket_path:
        code_seen, stdout, stderr = run(
            "ask", "--capability", "example.effect", "--socket", str(socket_path)
        )
    assert code_seen == exit_code, (stdout, stderr)
    assert f"{kind}: {code}: the reason the daemon gave" in stderr
    assert "generation_unsupported" not in stderr
    assert stdout == ""


def test_any_other_refusal_in_another_generation_is_still_could_not_ask(tmp_path: Path) -> None:
    refusal = {
        "contract_generation": 1,
        "code": "request_malformed",
        "message": "correlation does not match the published pattern",
        "retryable": False,
    }
    with answering(tmp_path / "d.sock", 400, refusal) as socket_path:
        code, stdout, stderr = run(
            "ask", "--capability", "example.effect", "--socket", str(socket_path)
        )
    assert code == exit_codes.EXIT_COULD_NOT_ASK, (stdout, stderr)
    assert "generation_unsupported" in stderr


#: What a daemon of this release answers for an admitted request when it was
#: composed without a policy authority, word for word, in the generation the
#: request declared (held on the daemon's side by
#: `test_an_admission_refusal_reads_in_every_served_generation.py`).
UNSERVED = {
    "evidence history": ["evidence", "history", "--scope", "local", "--from", "1"],
    "explain": ["explain", "--scope", "local", "--decision", "x"],
    "approvals approve": ["approvals", "approve", "--scope", "local", "--approval", "x"],
}


@pytest.mark.parametrize("name", sorted(UNSERVED))
def test_an_operation_a_daemon_does_not_serve_is_refused_as_such(tmp_path: Path, name: str) -> None:
    refusal = {
        "contract_generation": CONTRACT_GENERATION,
        "code": "operation_unknown",
        "message": "operation is not defined",
        "retryable": False,
    }
    with answering(tmp_path / "d.sock", 404, refusal) as socket_path:
        code, stdout, stderr = run(*UNSERVED[name], "--socket", str(socket_path))
    assert code == exit_codes.EXIT_REFUSED, (stdout, stderr)
    assert "refused: operation_unknown: " in stderr
    assert "operation is not defined" in stderr
    assert "hint:" not in stderr


def test_a_body_the_daemon_did_not_read_names_the_refusal_and_both_causes(tmp_path: Path) -> None:
    """A body past the bound a daemon reads is refused before its generation is,
    so the refusal is in the oldest generation served: this client cannot read
    it, names what it carried, and does not claim the daemon is older."""
    refusal = {
        "contract_generation": 1,
        "code": "request_malformed",
        "message": "Content-Length '70120' is past the 65536 bytes this daemon reads",
        "retryable": False,
    }
    with answering(tmp_path / "d.sock", 400, refusal) as socket_path:
        code, stdout, stderr = run(
            "ask", "--capability", "example.effect", "--scope", "local",
            "--correlation", "a" * 70000, "--socket", str(socket_path),
        )  # fmt: skip
    assert code == exit_codes.EXIT_COULD_NOT_ASK, (stdout, stderr)
    assert "could not ask: generation_unsupported: " in stderr
    assert "it carried the problem request_malformed" in stderr
    assert "Either the daemon is of an earlier release" in stderr
    assert "refused this request before reading which generation it speaks" in stderr
    assert stdout == ""


def test_a_bundle_exported_under_generation_one_still_verifies_offline(tmp_path: Path) -> None:
    vectors = {
        vector["name"]: vector
        for vector in load_json("domain", "evidence-export-manifest-vectors.json")["vectors"]
    }
    bundle = deepcopy(vectors["v2_intact_range"]["bundle"])
    recipe = vectors["v2_intact_range"]["manifest_version"]
    assert bundle["contract_version"] == "1"
    verdict = verify_export(bundle)
    assert verdict.manifest_hash_recomputes is True
    path = tmp_path / "old-bundle.json"
    path.write_text(json.dumps(bundle), encoding="utf-8")
    code, stdout, stderr = run("evidence", "audit", "--file", str(path), "--json")
    assert code == exit_for(verdict), (stdout, stderr)
    assert "Traceback" not in stderr
    assert list(_values_of(json.loads(stdout), "manifest_hash_recomputes")) == [True]
    # The version a bundle was exported under changes nothing in its check:
    # the same bundle restamped for this generation, and digested again,
    # reaches the same verdict and the same exit.
    restamped = {**bundle, "contract_version": str(CONTRACT_GENERATION)}
    restamped["manifest_hash"] = manifest_hash(restamped, version=recipe)
    again = tmp_path / "restamped.json"
    again.write_text(json.dumps(restamped), encoding="utf-8")
    code_again, stdout_again, _ = run("evidence", "audit", "--file", str(again), "--json")
    assert code_again == code
    assert list(_values_of(json.loads(stdout_again), "manifest_hash_recomputes")) == [True]


def _values_of(document: object, key: str):  # type: ignore[no-untyped-def]
    if isinstance(document, dict):
        for name, value in document.items():
            if name == key:
                yield value
            yield from _values_of(value, key)
    elif isinstance(document, list):
        for item in document:
            yield from _values_of(item, key)
