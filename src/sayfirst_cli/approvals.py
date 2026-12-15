# SPDX-License-Identifier: Apache-2.0
"""Read a suspended request, approve it, reject it — one person, nothing more.

Article 12's simple form: no signatures, no designation, one person's act. This
module reads the same way `trace` and `explain` do — through `reads.read` and
`reads.finish` — because `show` is exactly that shape, and `approve`/`reject`
answer the same document a `show` would: the record the act left behind, so a
caller renders one writer whichever of the three it asked for.

The daemon leaves the connection open after `read_approval` and
`resolve_approval`, as it does after every document it answers; only a stream
ends its connection. That is what lets a person read a wait and then end it
without reconnecting — and it is the daemon's behaviour, not a promise the
daemon owes across every future release. One command here ever does one
thing, so nothing in this module reads twice on the same connection and rule
C4's explicit reconnect never comes up.
"""

from __future__ import annotations

import argparse
import sys
from collections.abc import Callable, Mapping, Sequence
from typing import Final, TextIO

from sayfirst_contract.approvals import ApprovalResolution, Resolution

from . import reads, render


def _stated(value: object) -> str:
    """A member as a person reads it, with absence said rather than shown.

    The same rule `render._stated` applies, spelled here rather than imported:
    that helper is render's own, and a second module reaching into it is a
    second module that breaks when its name does.
    """
    return render.NOT_STATED if value is None else render.escape(value)


#: What a person reads for a member the daemon did not send (a daemon older
#: than the members), as against one it sent as `null`.
_UNKNOWN: Final = "unknown"
_NO_DIGEST: Final = "none declared"


def _requester(document: Mapping[str, object]) -> str:
    """Who asked, as the wait names them — never the person who resolved it.

    Only the published shape is read; absent, `null` or any other shape is
    `unknown`, never a Python repr of what the daemon sent.
    """
    principal = document.get("principal")
    if isinstance(principal, Mapping):
        kind, uid, name = principal.get("kind"), principal.get("uid"), principal.get("name")
        if (
            isinstance(kind, str)
            and isinstance(name, str)
            and isinstance(uid, int)
            and not isinstance(uid, bool)
        ):
            return f"{render.escape(kind)} {render.escape(name)} (uid {uid})"
    return _UNKNOWN


def _known(document: Mapping[str, object], name: str, *, null: str = _UNKNOWN) -> str:
    """A text member as sent: absent or not text is unknown; `null` says `null`."""
    value = document.get(name)
    if isinstance(value, str):
        return render.escape(value)
    return null if name in document and value is None else _UNKNOWN


def _write_approval(document: Mapping[str, object], stream: TextIO) -> None:
    """The members a person reads about one wait — read or resolved alike.

    `person` (who resolved it) only where the record has one: the contract renders it only then
    (article 12 names the person; a wait nobody acted on has none), so its
    absence is not « not stated » but no line at all.
    """
    stream.write(f"approval: {render.escape(document['approval_ref'])}\n")
    stream.write(f"decision: {render.escape(document['decision_ref'])}\n")
    # What the wait is about, before its state: two waits of one capability
    # differ here, by who asked and by the arguments' digest. The requester
    # (`requested_by`) is not `person`, who resolved it.
    stream.write(f"capability: {_known(document, 'capability')}\n")
    stream.write(f"scope: {_known(document, 'scope')}\n")
    stream.write(f"requested_by: {_requester(document)}\n")
    # `null` is not a published value of `rule_id`: it reads unknown.
    stream.write(f"rule: {_known(document, 'rule_id')}\n")
    stream.write(f"arguments_digest: {_known(document, 'arguments_digest', null=_NO_DIGEST)}\n")
    stream.write(f"state: {render.escape(document['state'])}\n")
    stream.write(f"requested_at: {render.escape(document['requested_at'])}\n")
    stream.write(f"deadline: {render.escape(document['deadline'])}\n")
    stream.write(f"resolved_at: {_stated(document.get('resolved_at'))}\n")
    stream.write(f"reason: {_stated(document.get('resolution_reason'))}\n")
    person = document.get("person")
    if isinstance(person, str):
        stream.write(f"person: {render.escape(person)}\n")


def _connection_parser(prog: str) -> argparse.ArgumentParser:
    """Every `approvals` subcommand shares the connection options and `--approval`."""
    parser = argparse.ArgumentParser(prog=prog, allow_abbrev=False)
    reads.add_connection_arguments(parser)
    parser.add_argument("--approval", required=True, help="the reference of the suspended approval")
    return parser


def _show(argv: Sequence[str], *, out: TextIO, err: TextIO) -> int:
    parser = _connection_parser("sayfirst approvals show")
    arguments = parser.parse_args(argv)
    connection = reads.open_connection(arguments, err)
    if isinstance(connection, int):
        return connection
    try:
        result = reads.read(lambda: connection.read_approval(arguments.scope, arguments.approval))
        return reads.finish(result, arguments, connection, out, err, _write_approval)
    finally:
        connection.close()


def _resolve(argv: Sequence[str], *, out: TextIO, err: TextIO, resolution: Resolution) -> int:
    parser = _connection_parser(f"sayfirst approvals {resolution.value}")
    parser.add_argument("--reason", default=None, help="why this decision was made")
    arguments = parser.parse_args(argv)
    connection = reads.open_connection(arguments, err)
    if isinstance(connection, int):
        return connection
    try:
        act = ApprovalResolution(arguments.scope, arguments.approval, resolution, arguments.reason)
        # Put exactly once (the transport's own rule): a failure here is
        # reported as what the transport classified it, never retried by this
        # command on the caller's behalf.
        result = reads.read(lambda: connection.resolve_approval(act))
        return reads.finish(result, arguments, connection, out, err, _write_approval)
    finally:
        connection.close()


def _approve(argv: Sequence[str], *, out: TextIO, err: TextIO) -> int:
    return _resolve(argv, out=out, err=err, resolution=Resolution.APPROVE)


def _reject(argv: Sequence[str], *, out: TextIO, err: TextIO) -> int:
    return _resolve(argv, out=out, err=err, resolution=Resolution.REJECT)


#: The three acts this distribution answers, each with the entry point that
#: owns its parser and its exit codes.
COMMANDS: Final[dict[str, Callable[..., int]]] = {
    "show": _show,
    "approve": _approve,
    "reject": _reject,
}


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        allow_abbrev=False,
        prog="sayfirst approvals",
        description="Read a suspended request, approve it, or reject it.",
    )
    commands = parser.add_subparsers(dest="command", required=True)
    for name in COMMANDS:
        commands.add_parser(name, allow_abbrev=False, add_help=False)
    return parser


def main(
    argv: Sequence[str] | None = None, *, out: TextIO | None = None, err: TextIO | None = None
) -> int:
    forwarded = list(sys.argv[1:] if argv is None else argv)
    if forwarded and (command := COMMANDS.get(forwarded[0])) is not None:
        return command(forwarded[1:], out=out or sys.stdout, err=err or sys.stderr)
    build_parser().parse_args(forwarded)
    raise AssertionError("argparse accepted an approvals command that has no entry point")
