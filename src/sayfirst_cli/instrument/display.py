# SPDX-License-Identifier: Apache-2.0
"""How a refusal the boundary raised into a governed program is shown when nobody handles it.

A boundary outcome carries what the control plane answered: a problem's detail,
a decision's capability, reason and reference. Left to the interpreter it would
reach the terminal raw, wherever the program let it escape — the main thread,
another thread, a followed child. So one hook is installed, by the launcher and
by the `sitecustomize` a followed child runs, around both `sys.excepthook`,
`threading.excepthook` and `sys.unraisablehook`:

- for an exception that is, wraps or groups a `BoundaryError` (through its
  cause, its context or its members) it writes the interpreter's own traceback (frames, the
  chain of causes and contexts, notes) with every component that is data
  escaped by `render.escape`, each message and each note as ONE value, so a line
  feed inside a message cannot forge a line;
- for anything else it calls the hook that was there before, so the rendering
  of every other exception is exactly the interpreter's.

A program that installs its own hook replaces this one, and what that hook
prints is the program's own output, relayed as written. What a program prints
itself (`traceback.print_exc()`, as `multiprocessing` does in a worker) is not
reached by any hook and is a limit of this module.
"""

from __future__ import annotations

import sys
import threading
import traceback
from types import TracebackType

from sayfirst_boundary import BoundaryError

from .. import render

_MARK = "_sayfirst_display_hook"


def _inert(te: traceback.TracebackException, seen: set[int]) -> None:
    """Escape every component of this exception, and of its chain, that is data."""
    if id(te) in seen:
        return
    seen.add(id(te))
    if hasattr(te, "_str"):
        te._str = render.escape(te._str, backslash=False)
    notes = getattr(te, "__notes__", None)
    if notes:
        te.__notes__ = [render.escape(note, backslash=False) for note in notes]
    for frame in te.stack:
        _ = frame.line  # read the source line while the file name is still true
        frame.filename = render.escape(frame.filename, backslash=False)
    for member in (te.__cause__, te.__context__):
        if member is not None:
            _inert(member, seen)
    for member in getattr(te, "exceptions", None) or ():
        _inert(member, seen)


def formatted(kind: type[BaseException], value: BaseException, tb: TracebackType | None) -> str:
    """The interpreter's traceback for this exception, with its data made inert."""
    te = traceback.TracebackException(kind, value, tb)
    _inert(te, set())
    return "".join(te.format())


def carries_the_plane(value: BaseException | None, seen: set[int] | None = None) -> bool:
    """Whether a boundary outcome is this exception, or sits in its chain or group.

    What the control plane said is in the outcome wherever it sits, so an
    exception that merely wraps one (a `finally` that raises, a `raise ... from`,
    a task group) is shown inert too. An exception with none anywhere in it is
    not this module's, and the interpreter shows it as it always did.
    """
    seen = set() if seen is None else seen
    if value is None or id(value) in seen:
        return False
    seen.add(id(value))
    if isinstance(value, BoundaryError):
        return True
    members = getattr(value, "exceptions", None) or ()
    return any(
        carries_the_plane(member, seen) for member in (value.__cause__, value.__context__, *members)
    )


def install() -> None:
    """Wrap the three hooks once; a second call finds the mark and does nothing."""
    previous = sys.excepthook
    if not getattr(previous, _MARK, False):

        def excepthook(
            kind: type[BaseException], value: BaseException, tb: TracebackType | None
        ) -> None:
            if carries_the_plane(value):
                sys.stderr.write(formatted(kind, value, tb))
            else:
                previous(kind, value, tb)

        setattr(excepthook, _MARK, True)
        sys.excepthook = excepthook
    previous_thread = threading.excepthook
    if not getattr(previous_thread, _MARK, False):

        def threadhook(args: threading.ExceptHookArgs) -> None:
            if carries_the_plane(args.exc_value):
                name = args.thread.name if args.thread is not None else "<unknown>"
                sys.stderr.write(f"Exception in thread {render.escape(name)}:\n")
                sys.stderr.write(formatted(args.exc_type, args.exc_value, args.exc_traceback))
            else:
                previous_thread(args)

        setattr(threadhook, _MARK, True)
        threading.excepthook = threadhook
    previous_unraisable = sys.unraisablehook
    if not getattr(previous_unraisable, _MARK, False):

        def unraisablehook(unraisable: sys.UnraisableHookArgs) -> None:
            if carries_the_plane(unraisable.exc_value):
                said = unraisable.err_msg or "Exception ignored in"
                if unraisable.object is not None:
                    said = f"{said}: {unraisable.object!r}"
                sys.stderr.write(f"{render.escape(said, backslash=False)}\n")
                sys.stderr.write(
                    formatted(unraisable.exc_type, unraisable.exc_value, unraisable.exc_traceback)
                )
            else:
                previous_unraisable(unraisable)

        setattr(unraisablehook, _MARK, True)
        sys.unraisablehook = unraisablehook
