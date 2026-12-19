<!-- SPDX-License-Identifier: Apache-2.0 -->
# Changelog

Every release of this client carries a section here, named for the version the project file
declares; a release with no section fails the gate.

## Unreleased

- `CODE_OF_CONDUCT.md` points to the project's code of conduct, kept in the
  control plane. The contact address is contact@fredaime.com in the
  `authors` of both distributions, in `TRADEMARKS.md` and in the publication
  checklist. Releases up to 0.4.0 keep the address they were published with.

- The README is reorganised. The quickstart comes first, with `uv tool install
  sayfirst` as the install. A new section states the security audit of 0.3.3,
  what 0.4.0 fixed and its three most serious open limits. The page on the index changes with
  the next release.
- The READMEs, the quickstart and a few lines of two other pages are brought
  to what 0.4.0 does; the quickstart is walked again from the index.

## 0.4.0

Contract generation 2, with the fixes and the documentation that ship beside
it. Upgrade the daemon first: this client speaks generation 2 only and needs a
daemon of 0.4.0, which serves generations 2 and 1; a daemon of 0.3.3 answers it
« could not ask » (exit 4). Several exit codes change, each named below; a
script that branches on them should be read against this list.

- **The contract and the boundary move to 0.4.0, which publish contract
  generation 2. This client speaks generation 2 only** and does not fall back
  to generation 1. A daemon of 0.3.3 answers a request of generation 2 with
  `generation_unsupported` in generation 1. This client reports it as « could
  not ask » (`generation_unsupported`, exit 4), names the problem the answer
  carried, and adds a hint line naming the two causes it cannot tell apart — a
  daemon of an earlier release, or a refusal given before the daemon read which
  generation the request speaks, such as a body past the bound it reads — with
  what to do about the first, and claims neither. `ask`, `explain`, the other
  reads, `instrument run` and `instrument verify` end the same way, with that
  hint; under `instrument run` that is one message and exit 4, with no
  traceback.
- **A generation is an integer.** An answer whose `contract_generation` is
  absent, a string, a float or a boolean is « could not ask »
  (`generation_unsupported`, exit 4), whatever it says: an `allow` stamped
  `"2"`, `2.0` or `true` is not an allow.
- **Admission refusals keep their own code.** A daemon refuses a peer it does
  not admit before it reads which generation the request speaks, so the
  refusal comes in the oldest generation it serves. This client reports those
  refusals (`peer_not_admitted`, `peer_uid_unmapped`,
  `peer_credential_unavailable`, `principal_groups_unavailable`) by their own
  code and message under any generation it knows, with the exit a daemon of
  0.3.3 gave them. Any other answer in another generation than the one asked in
  is « could not ask » with `generation_unsupported`, as above.
- **A request a daemon refuses before it reads its generation now exits 4.**
  Such a refusal is answered in generation 1, which this client does not read,
  so it exits 4 (`generation_unsupported`, naming the code the answer carried)
  where 0.3.3 exited 3 (`request_malformed`): a reference that makes the
  request line longer than the daemon reads (the daemon answers 414) to
  `explain --decision`, `trace --decision` and `approvals show|approve|reject
  --approval`, and an `ask` whose body is past the 65 536 bytes the daemon
  reads, such as a `--correlation` of 70 000 characters.
- **Generation 2 refuses control and formatting characters in what a caller
  sends.** Control characters, line and paragraph separators, directional
  formatting characters (U+206A to U+206F included) and lone surrogates are
  refused in `--correlation` (which is visible ASCII only), in `--reason` and in
  a declared delegation; such a request is refused by name
  (`request_malformed`, exit 3, where 0.3.3 exited 0) and nothing is recorded.
  The daemon of 0.4.0 still accepts them from a client that declares
  generation 1, and records written before keep them, so they can still reach
  this client's output from a daemon's records or from a bundle someone hands
  you — which the escaping below is for.
- **A delegation no declaration holds is refused before it is sent.**
  `SUDO_USER` or `DOAS_USER` carrying a character generation 2 refuses is sent
  as a declared delegation that the daemon refuses: `ask` exits 3
  (`request_malformed`) where 0.3.3 exited 0. One that no declaration holds at
  all — not UTF-8, or longer than 256 bytes — is refused by `ask` before it is
  sent, as `delegation_invalid` (the code a daemon gives it) with exit 3, where
  0.3.3 ended in a traceback and exit 1, this client's code for « deny ».
- **A bundle exported under generation 1** (`contract_version` `"1"`) still
  verifies offline.
- **Text output no longer writes raw control or bidirectional characters.**
  Every value the control plane or a file supplies (a `correlation`, a
  `reason`, a bundle member, a file name, a problem's message) goes through one
  function, `render.escape`, before it is written in prose, on standard output
  and standard error alike: C0 (tab, carriage return and newline included),
  DEL, C1, U+2028, U+2029, U+061C, U+200E-U+200F, U+202A-U+202E,
  U+2066-U+2069, the invisible U+200B, U+2060, U+FEFF and U+FFF9-U+FFFB, the
  tag block U+E0000-U+E007F and isolated surrogates are written as `\n`, `\r`,
  `\t`, `\xNN`, `\uNNNN` or `\UNNNNNNNN`, and a backslash is doubled; U+200C
  and U+200D are left alone. Member names the daemon invents are escaped like
  values. Pack diagnostics escape the same characters but leave backslashes as
  they are, so the rule they quote reads as the control plane states it.
  `--json` output is unchanged: it carries each value exactly, and the JSON
  encoder escapes it.
- **A refusal raised into a governed program is shown inert.** The traceback
  of a refusal the boundary raises into a program under `instrument run`, and
  that nobody handles, is written with every message, note and file name
  escaped, wherever it escapes: the main thread, another thread, or a child
  run with `--follow-children`. One hook, installed around `sys.excepthook`,
  `threading.excepthook` and `sys.unraisablehook` by the launcher and, after
  any `sitecustomize` the site already had, by the child's, writes the
  interpreter's own traceback (chain, notes). It does so for an exception that
  is, wraps (cause or context) or groups a refusal alike (`finally`, `raise
  ... from`, a task group); an exception with no refusal anywhere in it goes to
  the previous hook unchanged, and a hook the program installs itself still
  wins. The escaping changes no exit code. Not covered: a program that prints
  the traceback itself (`traceback.print_exc()`, as `multiprocessing` does in a
  worker). The governed program's own output and `sys.exit` message are
  relayed as written.
- **`approvals show`, `approve` and `reject` say what a wait is about:**
  `capability`, `scope`, `requested_by` (the principal who asked, not the
  person who resolved it, which stays `person`), `rule` and `arguments_digest`,
  before `state`. A member the daemon leaves out, or sends in a shape this
  client does not read, reads `unknown`; a `null` digest reads `none
  declared`. Every value is escaped; `--json` carries the record as the daemon
  sent it. Two waits of one capability now read differently, by who asked and
  by the digest of the arguments; this release still lists no waits in
  progress and `approve` asks for no confirmation, so the digest is the one
  thing that tells two such waits apart.
- **Exit codes of the evidence checks.** A bundle whose chain is broken, that
  misses a sequence without declaring it, whose manifest does not recompute,
  or whose rederivation differs now exits `6` from `evidence audit`, `export`
  and `exports`, where it exited `7` whenever the rederivation or the manifest
  could not conclude; the finding outranks the inability. A gap the plane
  declared as a loss of records (reason `dropped`, `torn` or `unflushed`, or a
  reason this client does not know) is also `6` on `audit` (by scope or
  `--file`), `export` and `exports`, where `audit --scope` answered `0`,
  provided the gap lies in the range checked (`--from` to `--to`); a gap
  declared `purged`, or outside that range, is shown and changes no code.
  `evidence exports DIR` now exits `7`, not `0`, for a file that is not a
  bundle or cannot be read and for a directory that holds no bundle. Scripts
  that treated `0` or `7` as « nothing wrong » for these cases must be
  revisited.
- **`sayfirst evidence export` creates the bundle readable by its owner
  only**, with mode `0600` instead of `0644`, whatever the umask (a umask that
  also removes the owner's own bits narrows it further); the file never exists
  with wider rights. Refusing to write over an existing file is unchanged.
- **No option is abbreviated any more:** `--cap` for `--capability` is a usage
  error (`2`) on every command. **`sayfirst ask --help` exits `64`** instead of
  `0`, so a help request is never read as an `allow`.
- **`instrument verify` starts its harness, and the interpreter it is handed
  to, with nothing of the working directory or of the script's directory on
  their import path** before the program starts: no `-m` start, no placeholder
  entry that a directory of the same name could answer, and no import the
  launcher leaves until the program's directory is at the head of the path. A
  module left in either directory (a `tomllib.py` or a `pkgutil.py`, say) is
  no longer imported by the verifier; the program still gets the path the
  interpreter would have given it. The program now runs in an interpreter
  started with `-P`: it reads `sys.flags.safe_path` as true, and a child it
  starts with `multiprocessing` inherits that flag.
- **The documentation says what this version does not establish.** In every
  deployment this version provides, a governed program can approve its own
  suspensions, and in per-user mode it can also edit its policy: an approval
  is not a person in the loop against a hostile program. `instrument verify`
  holds for a cooperative program only — a hostile one can forge its verdict —
  and is called a check rather than a proof, in its help as in the pages.
  `confirmed`, from an offline check of a bundle (`evidence audit --file`,
  `exports`), means the bundle is consistent with itself: no key and no
  signature are involved, so it is neither authentic nor complete, a
  fabricated bundle can be `confirmed` with `coverage: complete`, and entries
  removed from the end of a chain are not noticed. Output and exit codes are
  unchanged by this.
- **The workflows pin every action by commit**, with the release it names in
  a comment, and a guard in the test suite refuses an action pinned by a tag
  or a branch, a Docker action, a `docker://` reference, an image not pinned
  by digest, and a workflow spelling it cannot read. It reads the workflows
  with PyYAML (`pyyaml==6.0.3`), a dependency of the tests and the gate only,
  never of the distribution. Dependabot proposes updates to the pinned actions
  weekly; nothing is merged without review.
- The index pages of `sayfirst-cli` and `sayfirst` say what the product is in
  their first line, carry keywords and the classifiers that describe it (the
  console, the audience, Linux and macOS, security), and link to the issues,
  to the control plane's repository and to its page on the index. The pointer
  guard holds each of those links to the one address decided for it. Both
  READMEs open with the same summary and the same links.

## 0.3.3

- A second distribution is built from this repository: `sayfirst`, the product
  installed whole. It installs no code of its own. It depends on `sayfirst-cli`,
  `sayfirst-control-plane` and `sayfirstd` at its own version and names their
  three commands, so one install — `uv tool install sayfirst` — yields
  `sayfirst`, `sayfirst-daemon` and `sayfirstd`. `sayfirst-cli` is still the
  client alone: installing it still brings the contract and the boundary and
  never the daemon.
- The contract and the boundary move to 0.3.3, released with this client.
  `sayfirst-cli` itself changes in its version and its pins only.

## 0.3.2

- The contract and the boundary move to 0.3.2, which carries security fixes.
  Under `sayfirst instrument run`, an act a person approved now runs once;
  asked again, it waits under a new approval.
- The pages say that an allow produced by an approval carries no grant.

## 0.3.1

- **`instrument verify` says how a run ended when the program raised, too.** The harness said
  its own ending only for a program that returned, so a program that ended on an exception before
  a line of it was seen — a script that does not compile, a module whose bytecode another Python
  wrote — left no ending behind, and the command answered `4` and « the verification did not run
  to a conclusion »: « the control plane could not be asked », about a plane that had answered.
  It now answers `7`, « the verifier never saw the program's own code start », naming the
  exception the program ended on; the program's own traceback is still printed. For the same
  reason, a program that caught the abort of an unreadable chain and then raised an exception of
  its own now gets the chain's ending (`4`, the transport's own problem code and sentence) rather
  than the generic one.
- The contract and the boundary move to 0.3.1, released with this client.
- A `python` the shell cannot find is refused as before (64), and the refusal now names
  the `python3` on the same PATH.
- Every program the README and the quickstart run is spelled `python3 …`; the
  quickstart starts the daemon again before section 7, shows a closed epoch verified,
  and says how long a rejection stands.

## 0.3.0

- **`--socket` is optional for a per-user profile**, on every verb that opens a connection. Given
  none, the client looks at the per-user default address — the contract's own rule, the one a
  per-user daemon given no address binds by — and at nothing else: nothing is searched for, and
  whoever answers is still verified to be the expected account's process before a byte is sent. A
  `--socket` somebody typed is the address. A system profile is never given one and still names
  it (`64` otherwise). **What changes for a caller:** an invocation with no `--socket` used to end
  as a usage error (`2`); it now asks, and with nobody at the default address it answers « could
  not ask » (`4`), naming the address it looked at. `evidence audit` with neither `--file` nor
  `--socket` is an online audit at that address rather than a usage error. Needs the contract
  distribution that publishes the rule, which is the one after 0.2.0.
- **`--pack` takes the name of a pack this distribution ships** (`--pack subprocess`), as well as
  a directory. The spelling alone decides: a designation with a path separator in it, or `.` or
  `..`, is a directory; a bare word is a shipped pack's name and is never read as a directory of
  the working directory. **What changes for a caller:** a pack directory designated by a bare
  relative word (`--pack own-pack`) is now refused (`64`) with the spelling that names it
  (`--pack ./own-pack`). Absolute paths and paths with a separator are read exactly as before.
  `packs check` takes the same two spellings. `docs/PACKS.md` says why this is a designation and
  not a registry.
- **A target whose first word is `python`, `python3` or `python3.N` is run by that interpreter.**
  The whole command is handed to it, the boundary is installed in that process, and the client,
  the boundary and the contract are lent to it by name — three packages and their metadata, and
  nothing else of this environment. A program in a project's own environment therefore keeps its
  dependencies when this client is installed as a tool. The interpreter has to be Python 3.12 or
  later, and interpreter options are not carried. Before this, such a target was refused (`64`) as
  a script that does not exist; a target with no interpreter word runs as it always did.
- **An executable script hands over by its shebang.** An agent started as a console script
  (`-- ./myagent`) rather than as `python …` is run by the interpreter its shebang names —
  including `#!/usr/bin/env python3` — so a console-script agent in a project's environment keeps
  its dependencies too. A shebang naming this same interpreter, and a non-executable file, are
  unchanged. **What changes for a caller:** an executable whose shebang names another Python used
  to run in this command's interpreter and fail to import the project's packages; it now runs in
  the interpreter the shebang names.
- **A runner in the first position is refused** (`64`): `-- uv run app.py`, `-- poetry run app.py`
  and their kind start an interpreter the boundary is not in, so handing the runner over would
  govern nothing. The refusal names the two spellings that work — name the interpreter, or ask the
  runner for it once. Before, `uv` was reported as a script that does not exist.
- **`instrument verify` matches a run's records by a correlation it stamps, not by their
  connection.** A program that makes two effects of different kinds is two asks, and the shipped
  boundary holds one connection per grant, so its records span two connections. They are still one
  run's, told so by a per-run token the verifier stamps on every ask and the plane records on the
  effect (`correlation_source: boundary_supplied`). **The defect this fixes:** such a run reported
  the second effect `unjudged` and exited `7`; it now verifies clean. The token also tells a
  concurrent same-account run's records apart, which the connection check could not, and it holds
  the first record as well as the rest. Needs the boundary distribution that stamps it, the one
  after 0.2.0.
- **The `unjudged:` line names the reason the run actually recorded**, one per distinct cause,
  rather than always saying an effect named a start file. A count made of a damaged range, an
  interrupted walk, another execution's record or an uninterposed path now reads as what it was.
- `docs/PACKS.md` records, with the evidence, why no convenience pack for `requests`, `httpx`,
  `os.system` or a Postgres driver is shipped — a limit of the verifier, not of the classification.
  The verifier confirms an effect from a distinct CPython audit event and shares no state with the
  engine; `requests`/`httpx`/Postgres emit nothing distinct from `socket.connect`, and `os.system`'s
  module is `os`, which the engine imports throughout, so a pack for it would make the engine-
  agnosticism guard read every `import os` as a special case. Each could be governed by hand against
  `sayfirst-boundary`; none can be shipped as a verifiable pack without weakening a guard.
- **`instrument run --follow-children`** installs the boundary in the Python children the program
  spawns with its environment, before the child's code runs, so a program that starts workers or
  tools of its own has their effects governed too — and a grandchild started the same way. It works
  by a `sitecustomize` on the child's import path (`src/sayfirst_cli/instrument/follow.py`), needs
  this client installed in the interpreter the children run, and fails a child **closed** once the
  bootstrap runs: a child that cannot install the boundary raises before its program runs, and a
  child whose daemon is unreachable fails at the ask exactly as the parent does. A child the
  bootstrap never reaches is not followed and runs as it would without the flag: one started with
  `-S`, `-I` or `-E`, or given a `PYTHONPATH` of its own. It is `run`'s flag, not `verify`'s: a spawned
  child is a separate process the single-process proof cannot see (`harness.py` counts such a child
  as coverage it could not judge), so following would govern what the proof misses.
- With no `--socket` and nothing at the default address, `instrument run` says which address it
  looked at before the program starts. Nothing else about that run changes: a program that asks
  nothing still runs, and an effect a pack names still fails closed, as the program's own
  exception.
- The quickstart is three commands, and the page is a transcript of them.
- **`instrument run` ends with the outcome's own status when the program does not handle it.** A
  boundary outcome the program lets escape — denied, suspended, refused, could not ask — used to
  end the run as any uncaught exception does, with the interpreter's `1`, which is this client's
  « deny » for all four. The traceback is still the program's; the status is now `1`, `5`, `3` or
  `4`. A program that catches the outcome and exits on its own still ends with its own status.
- **`instrument verify` asks for every effect.** The boundary in front of a verified program holds
  no grant, so an identical effect repeated while a grant lived — answered with nothing asked and
  nothing recorded — is no longer reported `ungoverned` and stopped (`6`). `instrument run` still
  holds its grants (article 10).
- **`instrument verify` counts one spawn once.** `subprocess.Popen` creates its process through
  `os.posix_spawn` or, from Python 3.14, `_posixsubprocess.fork_exec`, both paths the subprocess
  pack names as not interposed, so one governed spawn was reported with an unjudged effect and
  `7`. A point may now name, among its `uninterposed_events`, the `inner_events` its own call
  raises; such an event is paired with the call it judged when it is that thread's very next event
  and carries the same argument vector, and is counted otherwise. The subprocess pack also names
  `_posixsubprocess.fork_exec`, which is how `multiprocessing` starts a process by default on Linux
  from 3.14, so such a start is counted instead of passing unseen.
- **`instrument verify` answers `3` for a chain read the plane refused**, as every other command
  does, rather than `4`; and `7` rather than `4` when it never saw the program's own code start,
  since the plane had been asked. `docs/PACKS.md` lists the statuses.
- **Every connection is bounded.** `ask`, every read and the verifier's chain walk wait at most
  five seconds for an answer; a far end that accepts and never answers is « could not ask » (`4`)
  instead of a command that hangs. A named `--socket` is made absolute once, so a program that
  changes directory asks the daemon it was pointed at (with the contract distribution of this
  release).
- **Smaller corrections.** A uid with no account name is spelled `user:<uid>`, as the daemon names
  it, instead of ending `instrument run` in a traceback; an `ask` answer nested past the reads'
  depth bound is an answer this client could not read (`4`), not a traceback; `evidence export`
  that cannot write its bundle says « could not save » (`7`); on Python 3.14, an `--out` path this
  client cannot look at is still refused (`64`) before anything is asked, and an entry
  `evidence exports` cannot look at is still « could not check » (`7`); `approvals` names the
  person who acted; `packs check` refuses a pack whose `uninterposed_events` or `inner_events` the
  verifier would refuse.
- **Interpreter hand-over.** A script whose shebang names a Python that is not there is refused
  (`64`) instead of being run by this client's own interpreter; an interpreter newer than the lent
  packages declare (3.15 and later) is refused; `--follow-children` under a named interpreter that
  does not have this client installed is refused, where every Python child used to die at
  start-up; and under `PYTHONSAFEPATH` the head of the import path is left as the interpreter gave
  it, where the launcher used to replace an entry of the person's own.
- The full gate runs on Python 3.12, 3.13 and 3.14, the interpreters `requires-python` admits.

- Every commit of a change is read for its sign-off on every pull request, and one that carries
  none is refused by name. A range that cannot be read is refused too, rather than reported as
  passing.
- The publication checklist carries every act the constitution names, in the order they are
  performed, and a guard fails when one of them stops being a line of it. The security policy says
  which of article 0's two paths this repository is published by: a fresh repository, never a
  change of visibility.
- The gate reduces on a machine with no contract instead of failing there. A test that asks for a
  command only when it runs — this client imports a verb when it dispatches it — is now stood
  down by name and counted, the way a module that could not be imported already was, and a run
  with the contract hidden is required to come back green rather than merely to collect.
- One of the two gate legs runs, decided by whether the control plane's public repository can be
  read at the tag this client pins. The question is asked once, of the remote, with no credential;
  a leg reporting that the contract is absent no longer runs on a machine where it is not.

## 0.2.0

- The evidence surface reads and verifies: `history` pages a scope, `audit` puts the served
  verdict beside a local check and names a finding wherever the two disagree, `export` saves a
  bundle a third party verifies offline with the contract distribution alone, and `exports`
  checks a directory of saved bundles without opening a socket.
- `instrument run` puts the boundary in front of somebody else's program, reversibly and writing
  nothing; `instrument verify` runs it again under the interpreter's own audit hook and proves,
  from that and the scope's evidence chain alone, that every effect of a named kind was preceded
  by a decision; `instrument apply` is reserved and refuses, saying so.
- `trace` reads back the record of one decision and follows it into the evidence that holds it:
  the record itself, and where it sits in the chain, bounded to the pages the read walks. Like
  every read from a daemon it names its scope explicitly, and it exits `0` on a read whatever the
  decision it read said.
- `explain` renders the reason the control plane gave for a decision — the rule it applied and
  the policy version it ran under — in the plane's own words, and composes none of its own. A
  client explains and invokes control semantics; it never derives them, and a command that
  reasoned here would be a second control plane with no evidence behind it.
- `packs list` prints the convenience packs this distribution ships, one line each with the path
  `--pack` accepts, and `packs check` reads one the way the engine will.
- `approvals` shows a suspended ask and ends the wait, so the next ask runs the body once.
- A verdict the verifier could not reach is rendered as it was given rather than as a negative
  fact about the chain.
- The release itself: this distribution moves to `0.2.0`, and installing it pins
  `sayfirst-contract==0.2.0` and `sayfirst-boundary==0.2.0` — the contract this client speaks and
  the runtime a governed program holds its grant in — at that version and no other. An
  installation of this version therefore carries exactly those two, and upgrading it moves all
  three together.
