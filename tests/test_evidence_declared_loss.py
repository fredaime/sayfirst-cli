# SPDX-License-Identifier: Apache-2.0
"""A declared loss of records, and a verdict the client re-derives as `differs`, exit 6.

A gap the plane declared with a reason that means records were lost (`dropped`,
`torn`, `unflushed`, or any reason this client does not know: failing closed) is
a finding on every path that checks evidence, and outranks « could not check ».
A `purged` gap is retention somebody chose: it is still shown and fails nothing.
"""

from __future__ import annotations

import io
import json
from copy import deepcopy

import pytest
from canned_daemon import answering_by_path
from documents import arguments, evidence_page
from sayfirst_contract.artifacts import load_json
from sayfirst_contract.evidence import verify_chain, verify_export
from sayfirst_contract.evidence_recipes import MANIFEST_V1, chained_document, manifest_hash
from sayfirst_contract.generation import CONTRACT_GENERATION

from sayfirst_cli import exit_codes
from sayfirst_cli.evidence import exit_for
from sayfirst_cli.main import main

VECTORS = {
    vector["name"]: vector["bundle"]
    for vector in load_json("domain", "evidence-export-manifest-vectors.json")["vectors"]
}
LOSSES = ["dropped", "torn", "unflushed", "vanished"]


def run(*argv):
    out, err = io.StringIO(), io.StringIO()
    code = main(["evidence", *argv], out=out, err=err)
    return code, out.getvalue(), err.getvalue()


def with_reason(gap, reason, previous):
    """The same gap, placed after `previous` with another reason."""
    return chained_document({**gap, "body": {**gap["body"], "reason": reason}}, previous)


def with_gap(reason):
    """The published intact range with one declared gap chained after it, re-sealed."""
    document = {
        **deepcopy(VECTORS["v1_intact_range"]),
        "contract_version": str(CONTRACT_GENERATION),
    }
    last = document["entries"][-1]
    gap = chained_document(
        {
            "scope": "local",
            "kind": "gap",
            "recorded_at": last["recorded_at"],
            "connection_id": "daemon",
            "principal": last["principal"],
            "body": {
                "reason": reason,
                "count": 2,
                "first_at": last["recorded_at"],
                "last_at": last["recorded_at"],
                "kinds": {"effect": 2},
            },
        },
        last,
    )
    document["entries"].append(gap)
    document["entry_count"] = len(document["entries"])
    document["to_sequence"] = gap["sequence"]
    # The chain verdict names no reason, so a reason the verifier does not define
    # is judged on a stand-in; the entry that is sealed into the bundle keeps its own.
    stand_in = [*document["entries"][:-1], with_reason(gap, "dropped", last)]
    document["verification"] = verify_chain(stand_in, scope="local", from_sequence=1).to_document()
    document["manifest_hash"] = manifest_hash(document, version=MANIFEST_V1)
    return document


def test_the_gapped_bundle_is_sound_but_for_the_gap():
    verdict = verify_export(with_gap("purged"))
    assert verdict.manifest_hash_recomputes is True
    assert verdict.chain.condition.value == "intact"
    assert verdict.coverage == "incomplete"


@pytest.mark.parametrize("reason", [*LOSSES, "purged"])
def test_offline_audit_and_exports_of_a_declared_gap(tmp_path, no_socket, reason):
    document = with_gap(reason)
    path = tmp_path / "gap.json"
    path.write_text(json.dumps(document), encoding="utf-8")
    expected = (
        exit_codes.EXIT_COULD_NOT_CHECK if reason == "purged" else exit_codes.EXIT_CHECK_FAILED
    )
    assert run("audit", "--file", str(path))[0] == expected
    assert run("exports", str(tmp_path))[0] == expected


@pytest.mark.parametrize("reason", [*LOSSES, "purged"])
def test_export_of_a_declared_gap(tmp_path, reason):
    document = with_gap(reason)
    routes = {"/scopes/local/evidence/export?": (200, document)}
    expected = (
        exit_codes.EXIT_COULD_NOT_CHECK if reason == "purged" else exit_codes.EXIT_CHECK_FAILED
    )
    with answering_by_path(tmp_path / "d.sock", routes) as address:
        code, _, stderr = run(
            "export",
            "--scope",
            "local",
            "--socket",
            str(address),
            "--from",
            "1",
            "--out",
            str(tmp_path / "saved.json"),
        )
    assert code == expected
    assert stderr == ""


@pytest.mark.parametrize("reason", [*LOSSES, "purged"])
def test_audit_by_scope_of_a_declared_gap(tmp_path, entries, reason):
    pages = [evidence_page(entries)]
    pages[0]["verification"]["declared_gaps"] = [{"sequence": 2, "reason": reason, "count": 3}]
    with answering_by_path(tmp_path / "d.sock", {"/scopes/": (200, pages)}) as address:
        code, stdout, stderr = run("audit", *arguments(address))
    assert f"gap: sequence 2 reason {reason} count 3\n" in stdout
    assert stderr == ""
    assert code == (0 if reason == "purged" else exit_codes.EXIT_CHECK_FAILED)


def test_a_declared_loss_in_a_chain_verdict_is_a_finding():
    verdict = verify_export(with_gap("torn"))
    assert exit_for(verdict, declared_loss=True) == exit_codes.EXIT_CHECK_FAILED
    assert exit_for(verdict) == exit_codes.EXIT_COULD_NOT_CHECK


def test_a_rederivation_that_differs_outranks_an_unknown_manifest_recipe(tmp_path, no_socket):
    """A forged decision under a recipe name this client does not know is still `differs`."""
    document = {
        **deepcopy(VECTORS["v3_closed_epoch_with_present_policy"]),
        "contract_version": str(CONTRACT_GENERATION),
        "manifest_version": "sayfirst/manifest/v99",
    }
    verdict = verify_export(document)
    assert verdict.manifest_hash_recomputes is None
    assert verdict.overall.value == "differs"
    assert exit_for(verdict) == exit_codes.EXIT_CHECK_FAILED
    path = tmp_path / "forged.json"
    path.write_text(json.dumps(document), encoding="utf-8")
    assert run("audit", "--file", str(path))[0] == exit_codes.EXIT_CHECK_FAILED
    assert run("exports", str(tmp_path))[0] == exit_codes.EXIT_CHECK_FAILED


@pytest.mark.parametrize(
    ("window", "gap_at", "expected"),
    [
        (("1", "3"), 4, 0),  # after --to
        (("2", "3"), 1, 0),  # before --from
        (("1", "3"), 3, exit_codes.EXIT_CHECK_FAILED),  # inside
        (("1", "3"), 1, exit_codes.EXIT_CHECK_FAILED),  # at the first edge
        (("2", None), 3, exit_codes.EXIT_CHECK_FAILED),  # open-ended range
    ],
)
@pytest.mark.parametrize("reason", ["dropped", "torn", "unflushed", "vanished"])
def test_audit_by_scope_counts_only_the_losses_inside_the_range_checked(
    tmp_path, entries, window, gap_at, expected, reason
):
    """The daemon serves the gaps of a whole page; this check answers for its range."""
    first, last = window
    start = int(first)
    pages = [evidence_page(entries[start - 1 :], from_sequence=start, verified_entries=entries)]
    pages[0]["verification"]["declared_gaps"] = [{"sequence": gap_at, "reason": reason, "count": 1}]
    command = ["--scope", "local", "--from", first, *(["--to", last] if last else [])]
    with answering_by_path(tmp_path / "d.sock", {"/scopes/": (200, pages)}) as address:
        code, stdout, stderr = run("audit", *command, "--socket", str(address))
    assert f"gap: sequence {gap_at} reason {reason} count 1\n" in stdout
    assert stderr == ""
    assert code == expected


@pytest.mark.parametrize("missing", ["manifest_hash", "scope", "from_sequence"])
def test_a_bundle_declaring_a_loss_is_6_on_both_offline_paths_whatever_it_lacks(
    tmp_path, no_socket, missing
):
    document = with_gap("torn")
    del document[missing]
    (tmp_path / "gap.json").write_text(json.dumps(document), encoding="utf-8")
    assert run("audit", "--file", str(tmp_path / "gap.json"))[0] == exit_codes.EXIT_CHECK_FAILED
    assert run("exports", str(tmp_path))[0] == exit_codes.EXIT_CHECK_FAILED
