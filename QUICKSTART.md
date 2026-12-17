<!-- SPDX-License-Identifier: Apache-2.0 -->
# Quickstart

Three commands take a machine from nothing to a real control plane governing a
Python program you already have:

```console
$ uv tool install sayfirst
$ sayfirst-daemon up --quickstart
$ sayfirst instrument run --pack subprocess --scope local -- python3 my_agent.py
```

Everything on this page was run against 0.4.0 as it is published on PyPI
(2026-12-16), in this order, before it was written down: the commands are
pasted from that run, and so are their answers. The run installed it with
`uv tool install sayfirst==0.4.0`, in a home directory made for it, on a PATH
with `python3` and no `python`, in a shell with neither repository on any
path. Paths are written the way they read under an ordinary account (`~`, `you`,
and `/run/user/1000` for the runtime directory); a traceback is cut with `…`.
Your identifiers, timestamps, sizes and hashes will differ; the shapes will
not. Two things were not run, and show no answer: the commands of section 8 that
name `/srv`, and the builds from checkouts in section 1, of which only the
install they end in is shown.

## What you need

- Linux or macOS. The control plane listens on a local socket and reads who
  is calling from the kernel; there is no port and nothing that takes a token.
- Python 3.12, 3.13 or 3.14 as `python3` on your PATH (Linux distributions
  and macOS name it that; inside an activated virtual environment `python`
  works too), and [`uv`](https://docs.astral.sh/uv/). The walk used
  uv 0.12 and Python 3.14.
- A home directory that only you can write. The daemon refuses to start if
  the socket's directory, or any directory on the way to it, can be written
  by a group or by others and is not sticky (`socket_directory_unprotected`,
  exit `78`), and `up` refuses a `~/.sayfirst/quickstart` that other accounts
  can reach (« make it private with: chmod 700 … », exit `78`); and the daemon,
  started by `up` or by `serve`, refuses a policy directory, or a directory
  above it, that a group can write (`policy_unavailable_at_start … exposed:
  group_write`, exit `78`). Each says so instead
  of starting.

## 1. Install

```console
$ uv tool install sayfirst
Resolved 6 packages in 449ms
Prepared 6 packages in 33ms
Installed 6 packages in 3ms
 + sayfirst==0.4.0
 + sayfirst-boundary==0.4.0
 + sayfirst-cli==0.4.0
 + sayfirst-contract==0.4.0
 + sayfirst-control-plane==0.4.0
 + sayfirstd==0.4.0
Installed 3 executables: sayfirst, sayfirst-daemon, sayfirstd
```

One environment, three commands: `sayfirst` is the client you type, the daemon
is `sayfirst-daemon`, and `sayfirstd` is the daemon's operator surface
(`status`, `whoami`). The `sayfirst` distribution installs no code of its own;
it brings the other five, at its own version, and builds nothing. The answers
above are those of `uv tool install sayfirst==0.4.0`, which names the version
this page was run against.

**Coming from the three-package install.** Earlier pages, those of 0.3.3 and
0.4.0 included, installed the same three commands as one tool, `sayfirst-cli`, with `uv tool install sayfirst-cli
--with-executables-from sayfirst-control-plane --with-executables-from
sayfirstd`. If that tool is installed, `uv` refuses to write a command another
tool already owns:

```console
$ uv tool install sayfirst
…
error: Executables already exist: sayfirst, sayfirst-daemon, sayfirstd (use `--force` to overwrite)
```

Stop the daemon the old tool started, remove the old tool, and install again.
The policy, the configuration and the evidence under `~/.sayfirst/quickstart`
are kept:

```console
$ sayfirst-daemon down
SayFirst Control Plane not running
$ uv tool uninstall sayfirst-cli
Uninstalled 3 executables: sayfirst, sayfirst-daemon, sayfirstd
$ uv tool install sayfirst
…
Installed 3 executables: sayfirst, sayfirst-daemon, sayfirstd
```

**From checkouts instead.** A contributor installs the same thing from the two
repositories' trees,
<https://github.com/fredaime/sayfirst-control-plane> and
<https://github.com/fredaime/sayfirst-cli>: build the wheels, then install them
with nothing fetched.

```console
$ (cd /path/to/sayfirst-control-plane && uv build --all-packages --wheel --out-dir ~/wheels)
$ (cd /path/to/sayfirst-cli && uv build --wheel --out-dir ~/wheels && uv build --wheel umbrella --out-dir ~/wheels)
$ uv tool install --no-index --find-links ~/wheels sayfirst
```

`--no-index` keeps the install to the wheels you built: the index carries the
same version numbers, and an installer allowed to look there could take the
published files instead of your trees.

## 2. Start a control plane

```console
$ sayfirst-daemon up --quickstart
SayFirst Control Plane ready
mode: per_user
socket: /run/user/1000/sayfirst/daemon.sock
policy: ~/.sayfirst/quickstart/policy.toml
evidence: ~/.sayfirst/quickstart/evidence
integrity grade: observability (the caller can write the store; the chain detects accidental corruption only)
grade re-evaluation interval: 30 seconds
privacy provider: none (captured content is recorded as given)
evidence emission: delivering
log: ~/.sayfirst/quickstart/daemon.log
pid: 3606755
wrote: ~/.sayfirst/quickstart/policy.toml
wrote: ~/.sayfirst/quickstart/daemon.toml
stop: sayfirst-daemon down
```

That is the real daemon — the one `sayfirst-daemon serve --config` starts —
running in the background, in per-user mode, on two files it wrote because they
were not there. « Ready » is said only after the daemon has **answered** a
status request over its socket, and the four lines from `integrity grade:` down
are that answer, in the daemon's own words. The grade is `observability`
because in per-user mode you can write the store you are asking about; the
quickstart does not get to say anything better than the daemon does. The same
sharing means the program you govern here can edit the policy and approve its
own suspensions: this mode shows how the pieces work with a program that behaves
as asked, and does not put a person in the loop against one that does not.

Everything lives in one private directory (`0700`, files `0600`):

```console
$ ls -la ~/.sayfirst/quickstart
total 16
drwx------ 3 you you  160 Dec 17 22:53 .
drwx------ 3 you you   60 Dec 17 22:53 ..
-rw------- 1 you you    0 Dec 17 22:53 daemon.lock
-rw------- 1 you you   74 Dec 17 22:53 daemon.log
-rw------- 1 you you  247 Dec 17 22:53 daemon.run.json
-rw------- 1 you you  584 Dec 17 22:53 daemon.toml
drwx------ 5 you you  120 Dec 17 22:53 evidence
-rw------- 1 you you 3223 Dec 17 22:53 policy.toml
```

`daemon.run.json` is what `up` knows about the daemon it started: its pid, the
instant the kernel says that process began (tied to this boot), and the socket,
policy and evidence it was started on. `daemon.lock` is taken by `up` and `down`
while they read that record, start or stop the daemon, and write the record
back, so two of them never race; the daemon itself does not hold it.

**`policy.toml` is yours.** Open it: it is commented TOML that says what a rule
is and what the three outcomes mean, and it starts with three behaviours so
that each can be seen without an edit — starting a process (`process.spawn`)
is allowed, opening a URL (`net.egress`, what `--pack http-client` asks about)
waits for a person, for ten minutes at most, and opening a database (`database.open`) is named by no
rule and is therefore denied. It names your account, because a rule is for the
principals it names; the daemon learns who is asking from the socket, never
from the file.

**Running the command again never writes over it.** A second `up --quickstart`
finds the daemon it started and says `SayFirst Control Plane already running`
(and prints the same lines about it, without the `wrote:` ones);
after a `down` it starts again on the files as you left them. A file is only
ever written when it is missing — delete `policy.toml` to get the starter back.
A policy the daemon cannot read is the daemon's own refusal
(`policy_unavailable_at_start`, exit `78`), never a reason to replace your file.

## 3. Govern a program

`my_agent.py`, in a directory of its own:

```python
import subprocess

subprocess.run(["echo", "hello"], check=True)
```

```console
$ sayfirst instrument run --pack subprocess --scope local -- python3 my_agent.py
hello
```

The program ran with the boundary in front of `subprocess`: before the process
was started the control plane was asked, it answered `allow`, and it recorded
that. What the control plane says about itself and what it recorded, read back
from it:

```console
$ sayfirstd status
verified: true (server_uid 1000, expected 1000)
contract generation: 2 (supported: 2, 1)
integrity grade: observability (the caller can write the store; the chain detects accidental corruption only)
grade re-evaluation interval: 30 seconds
privacy provider: none (captured content is recorded as given)
evidence emission: delivering
$ sayfirst evidence history --scope local --from 1 --all
1 composition daemon 62ead2c62f450bb9521c449daaf39dfe0a2e5d2da2e6bfa17c42eb09a3b6b4bd
2 grade f7d8d146-05a0-43be-9ff4-8bad73d4bc99 e06d7275774518a6850adf8b7ba66b7717ad0511c06d3478f95774adb8311d0c
3 grade 698f0e51-ae5e-4b9f-b0f2-ebb2a8d041f6 671522353a1cd63286b4290e6df9127bd9e1505e77243554e4840cd805c7d80e
4 grade 2ab04584-a93b-4944-9dc9-b515171e63c4 d04a8188d3a9ab1ae284da82223046fc98544fdc428784cb5521e8a126399a40
5 effect 2ab04584-a93b-4944-9dc9-b515171e63c4 00c2b05ccf875e7b62533979d4712aa183410631413f059f041f86968022d8ae
6 grade 5ceb579c-8b45-452c-a6b5-07838a5c53df 0b88ccd72a00b82f032faee0f67eea12e982ab740fabb154c5325a183ccd54cf
7 grade 4c0504da-15c2-4928-b1e4-665e16477bff c6b2ef3f86ea90f6bb78a0820cec3acd126e149fc7b118e43d25da55645385fb
next_from: none
```

Each `effect` line is one decision about one governed call. Three things in
that command are worth a sentence each.

- **`--pack subprocess` is an instrumentation pack, not a policy.** A pack says
  *which calls are asked about* — here, starting a process, under the
  capability `process.spawn`. What the answer is belongs to the policy, in the
  daemon. A bare word names a pack this distribution ships (`sayfirst packs
  list`: `database`, `http-client`, `subprocess`); a pack of your own is a
  directory, spelled with a separator: `--pack ./my-pack`.
- **No `--socket`.** A per-user daemon given no address serves at
  `$XDG_RUNTIME_DIR/sayfirst/daemon.sock` (or `~/.sayfirst/run/daemon.sock`
  where there is no runtime directory), and a client given none looks at that
  one name. Nothing is searched for, and whoever answers is still verified to be
  your own account's process before a byte is sent. `--socket PATH` overrides
  it, and system mode always names it.
- **`python3` means your `python3`.** The program is handed to the interpreter
  you named, found the way your shell finds it, with the boundary installed in
  that process — so a program living in a project's environment keeps its own
  dependencies. Here `~/project` has an environment of its own
  (`uv venv`, then `uv pip install humanize`) holding a package the `sayfirst`
  tool does not, and `real_agent.py` uses it:

```python
import sys

import humanize

print("hello from the project's own interpreter")
print("running under", sys.prefix)
print("imported:", humanize.naturalsize(1_000_000))
```

  In `~/project`, with its environment activated, `python3` is that
  environment's:

```console
$ . .venv/bin/activate
$ sayfirst instrument run --pack subprocess --scope local -- python3 real_agent.py
hello from the project's own interpreter
running under ~/project/.venv
imported: 1.0 MB
```

  Without the activation the same command finds the system `python3`, and the
  program stops at its import (`ModuleNotFoundError: No module named 'humanize'`).

  An agent started as a console script rather than as `python3 …` is handed
  over the same way: `-- ./myagent` reads the executable's shebang
  (`#!…/.venv/bin/python`) and runs it under that interpreter. Named without an
  interpreter (`-- my_agent.py`, or `-- -m package`), a program runs inside the
  interpreter that carries `sayfirst` itself, which as a `uv` tool has none of
  your project's packages. A runner in that place — `-- uv run app.py` — is
  refused, because it would pick an interpreter the boundary is not in; name the
  interpreter instead. The named interpreter has to be Python 3.12 or later. An
  option after the interpreter's name is refused (`-- python3 -u real_agent.py`
  exits `64`: « found no file to run at '-u' »); an option the interpreter also
  reads from the environment reaches it that way —
  `PYTHONUNBUFFERED=1 sayfirst instrument run …` runs the program unbuffered.
  A `python` the shell cannot find is refused (`64`), and the refusal says the
  same PATH has a `python3`.

## 4. Change the policy

Open `~/.sayfirst/quickstart/policy.toml`, find the rule for `process.spawn`,
and change one word — `outcome = "allow"` to `outcome = "deny"`. Save. Nothing
is restarted; the daemon reads the file when it decides.

```console
$ sayfirst instrument run --pack subprocess --scope local -- python3 my_agent.py
Traceback (most recent call last):
  …
sayfirst_boundary.errors.Denied: denied: process.spawn (policy_denies, ef835d3e-bf32-4ea3-aad5-2001e479c7b9)
$ echo $?
1
```

No `hello`: the process was never started. The refusal is an exception raised
inside your program, at the call — yours to catch. A program that catches it
ends however it chooses; one that catches nothing ends with its traceback, and
`instrument run` then ends with that outcome's own status — `1` for a denial —
rather than the interpreter's `1` for any exception at all, which would read a
suspension or an unreachable control plane as a denial too.

Now `outcome = "suspend"`:

```console
$ sayfirst instrument run --pack subprocess --scope local -- python3 my_agent.py
Traceback (most recent call last):
  …
sayfirst_boundary.errors.Suspended: suspended: process.spawn awaits approval bea4e149-b949-41ab-afd5-2df4d0f775fb
$ echo $?
5
```

Nothing ran, and a person is being waited for. Read the wait, then end it:

```console
$ sayfirst approvals show --approval bea4e149-b949-41ab-afd5-2df4d0f775fb --scope local
approval: bea4e149-b949-41ab-afd5-2df4d0f775fb
decision: 5d3df3fe-6ee4-4036-9e0e-d19cbbfaa8b9
capability: process.spawn
scope: local
requested_by: user you (uid 1000)
rule: local-processes-run
arguments_digest: sha256:5ac49af9d62ef8e8247baca710665642b23b7ab674e631ebb2a23b2e831c3fbd
state: pending
requested_at: 2026-12-17T21:53:33.050775Z
deadline: 2026-12-17T21:58:33.050775Z
resolved_at: not stated
reason: not stated
$ sayfirst approvals approve --approval bea4e149-b949-41ab-afd5-2df4d0f775fb --scope local --reason "checked by hand"
approval: bea4e149-b949-41ab-afd5-2df4d0f775fb
decision: 5d3df3fe-6ee4-4036-9e0e-d19cbbfaa8b9
capability: process.spawn
scope: local
requested_by: user you (uid 1000)
rule: local-processes-run
arguments_digest: sha256:5ac49af9d62ef8e8247baca710665642b23b7ab674e631ebb2a23b2e831c3fbd
state: approved
requested_at: 2026-12-17T21:53:33.050775Z
deadline: 2026-12-17T21:58:33.050775Z
resolved_at: 2026-12-17T21:53:37.824525Z
reason: checked by hand
person: user:you
$ sayfirst instrument run --pack subprocess --scope local -- python3 my_agent.py
hello
```

That run is the one execution the person's act authorised: run it once more and
it waits again, under a new approval. Running it *while* the wait is open
returns the same approval rather than opening a second. `approvals reject` ends
a wait the other way: every run of the same program is then denied with
`approval_rejected` until that wait's deadline — five minutes here, since the
rule you edited names no `review_deadline_seconds` — and a restart of the daemon
forgets it.

## 5. Check it

Put the rule back to `"allow"`, and ask for a check rather than a run:

```console
$ sayfirst instrument verify --pack subprocess --scope local -- python3 my_agent.py
hello
governed subprocess subprocess.Popen process.spawn events=1
inspected: subprocess
target exit: 0
$ echo $?
0
```

`verify` runs the program under the interpreter's own audit hook and checks each
effect of a kind the pack names against the chain the daemon kept. `governed`
holds for a cooperative program only — a hostile one can forge the verdict — and
says exactly one thing: every such effect this run made was preceded by a
recorded `allow`, for your account, after the run began. It is not a claim
about paths the run did not take — a point no effect reached is `not-exercised`
and exits `7`, never `0` — nor about calls the pack does not interpose;
[`docs/PACKS.md`](docs/PACKS.md) states what the check matches and what it does
not. The program's own output arrives on the error stream, so the report is
alone on stdout.

`confirmed`, below, means a bundle is consistent with itself: no key and no
signature are involved, so it does not say the bundle is authentic or complete.

## 6. Stop, and what a stopped control plane means

```console
$ sayfirst-daemon down
SayFirst Control Plane stopped (pid 3606755)
policy and evidence are kept under ~/.sayfirst/quickstart
```

`down` stops the daemon `up` started and no other: it signals the recorded
process only when that process still began at the recorded instant, as the
kernel reports it for this boot. A record whose process is gone is removed and
nothing is signalled; a living process whose start this command cannot read is
left running, with its record, and `down` says so and exits `1`; a daemon you
started yourself with `serve` is left running, and `down` says so. The daemon
closes its evidence epoch on the way out, and removes its socket.

With no control plane, nothing is permitted and nothing is called a denial:

```console
$ sayfirstd status
socket: /run/user/1000/sayfirst/daemon.sock (the per-user default; no --socket was given)
verified: false (server_uid None, expected None)
unreachable: [Errno 2] No such file or directory
```

It exits `4`, like every read that could not ask.

```console
$ sayfirst ask --capability process.spawn
socket: /run/user/1000/sayfirst/daemon.sock (the per-user default; no --socket was given)
verified: false (server_uid not stated, expected not stated)
could not ask: unreachable: [Errno 2] No such file or directory
retryable: true
$ echo $?
4
$ sayfirst instrument run --pack subprocess --scope local -- python3 my_agent.py
socket: /run/user/1000/sayfirst/daemon.sock (the per-user default; no --socket was given)
nothing is there now, so an effect these packs name will fail closed; `sayfirst-daemon up --quickstart` starts a control plane at that address
Traceback (most recent call last):
  …
sayfirst_boundary.errors.CouldNotAsk: could not ask: [Errno 2] No such file or directory
$ echo $?
4
```

The effect did not happen. A governed program with nobody to ask fails closed,
ends « could not ask », and the address nobody typed is named so that you know
where it looked.

The exit codes of `sayfirst ask`, in one line: `0` allow, `1` deny, `5`
suspend, `3` the request was refused, `4` the control plane could not be asked —
and `instrument run` ends with the same numbers when a program lets the outcome
escape.

## 7. Asking by hand, and reading back

Section 6 left the control plane stopped; start it again:

```console
$ sayfirst-daemon up --quickstart
SayFirst Control Plane ready
…
```

The same three outcomes without a program. `--scope` defaults to `local` for
`ask`, and every other read names it:

```console
$ sayfirst ask --capability process.spawn
verified: true (server_uid 1000, expected 1000)
outcome: allow
reason: policy_allows
capability: process.spawn in scope local
decision: 377bc601-9936-4d59-abc6-7b5c8f91c5a6 at 2026-12-17T21:53:52.315463Z
policy version: sha256:4ee252b57c83331692b60ecb4adcf2a47347a98df7b8f2d0286e2862ce4ce056
$ sayfirst ask --capability net.egress
verified: true (server_uid 1000, expected 1000)
outcome: suspend
reason: policy_requires_review
capability: net.egress in scope local
decision: 2a9e6aae-6884-488c-8d21-08b572b14311 at 2026-12-17T21:53:52.392154Z
policy version: sha256:4ee252b57c83331692b60ecb4adcf2a47347a98df7b8f2d0286e2862ce4ce056
approval: e773a039-050d-48d1-a051-f1f044dd1240
$ sayfirst ask --capability database.open
verified: true (server_uid 1000, expected 1000)
outcome: deny
reason: policy_absent
capability: database.open in scope local
decision: 9ca4e020-1e1e-4575-9573-d5d1a6ed9e1b at 2026-12-17T21:53:52.469119Z
policy version: sha256:4ee252b57c83331692b60ecb4adcf2a47347a98df7b8f2d0286e2862ce4ce056
```

The first line of each says the daemon proved who it is: the socket's owner is
the account you expected. The three exit `0`, `5` and `1`. The denial's reason
is `policy_absent`: no rule names the capability, which is not the same as a
rule saying no.

One decision, explained in the daemon's own words and traced into the chain:

```console
$ sayfirst explain --scope local --decision 377bc601-9936-4d59-abc6-7b5c8f91c5a6
decision_ref: 377bc601-9936-4d59-abc6-7b5c8f91c5a6
scope: local
capability: process.spawn
outcome: allow
reason: policy_allows
rule_id: local-processes-run
policy_version: sha256:4ee252b57c83331692b60ecb4adcf2a47347a98df7b8f2d0286e2862ce4ce056
decided_at: 2026-12-17T21:53:52.315463Z
…
$ sayfirst trace --scope local --decision 377bc601-9936-4d59-abc6-7b5c8f91c5a6 | tail -1
chain: sequence 37, entry_hash 8cc79830b77306fed61c11b7b30ec93bcd9dddec8b115b81a52adfa2063708b2, grade observability
```

Every read is itself recorded: `history`, `explain`, `trace` and `export` each
append entries to the chain, so reading it back makes it longer.

Prose output shows every value the control plane or a file supplied with the
characters a terminal would obey written out instead: control characters
(including tab, carriage return and newline inside a value), DEL, the C1
range, the line and paragraph separators, the bidirectional controls, the
invisible U+200B, U+2060, U+FEFF and U+FFF9-U+FFFB and the tag block
U+E0000-U+E007F appear as `\n`, `\r`, `\t`, `\xNN`, `\uNNNN` or `\UNNNNNNNN`,
and a backslash is doubled so that `\\x1b` always means a literal backslash
followed by `x1b`. Accents, emoji, spaces and the joiners U+200C and U+200D are
left alone. Member names are escaped like values. Pack diagnostics leave
backslashes as they are, so a quoted pattern reads as published. What the
governed program itself writes (its output, its `sys.exit` message, what a
hook it installed prints) is relayed as written. A refusal the boundary raises
into the program and nobody handles is printed with its traceback escaped, in
the main thread, in another thread and in a followed child alike, whether it
escapes bare, wrapped in another exception, in an exception group, or from an
exit handler or a finalizer. One that ends the program because the daemon
answered in another contract generation than this client speaks is not shown
as a traceback: `instrument run` says so in one escaped message, adds the hint
line `ask` gives, and exits `4`. A traceback the program prints itself
(`traceback.print_exc()`, as `multiprocessing` does in a worker) is not reached
and is written as the program wrote it. `--json` is not prose and is not changed: it
carries the value exactly, and the standard JSON encoder escapes it.

A bundle exported while the daemon's current epoch is open is checked as far as
it can be and says so — the chain is intact and the manifest recomputes, but
coverage is `unknown`, and the command exits `7`, « could not check », not
« broken »:

```console
$ sayfirst evidence export --scope local --from 1 --out bundle.json
local_check: unverifiable
manifest: recomputes
chain: intact
coverage: unknown
issue: coverage_unknown
verification: intact
saved: bundle.json (46 entries)
$ echo $?
7
```

### A closed epoch, verified

`down` closes the daemon's evidence epoch and `up` opens the next, and only a range
inside a closed epoch can be checked whole. The history shows where the epoch closed —
the `recovery` entry just before the next `composition`:

```console
$ sayfirst evidence history --scope local --from 1 --all | grep -E 'recovery|composition'
1 composition daemon 62ead2c62f450bb9521c449daaf39dfe0a2e5d2da2e6bfa17c42eb09a3b6b4bd
32 recovery daemon 4f3cfe92bf2de0c79fae1e9f039e6c3a4b7defa6200e98bc35ea22912f8ac6be
33 composition daemon dadb228c9f6b35835e081cc2132b4ece642fa2183efeb94a05f152630ab60034
```

Export up to that entry with `--to`:

```console
$ sayfirst evidence export --scope local --from 1 --to 32 --out closed.json
local_check: unverifiable
manifest: recomputes
chain: intact
coverage: complete
verification: intact
saved: closed.json (32 entries)
```

Coverage is `complete` — every entry the bundle carries lies in an epoch the daemon closed (the bundle says so itself, and nothing here checks that nothing was cut from its end) — and the check still says
`unverifiable`, exit `7`, because section 4 put a person in that range: an approval,
and every decision that follows from one — the run it authorised, and any
`approval_rejected` denial — re-derives as `unverifiable` with the cause
`reason_outside_recipe`. A policy file cannot re-derive a human act, and the
verifier says so rather than counting it (`--json` shows each decision's
cause). A range with no person's act in it verifies — here the same epoch up
to the suspension's own entry, before anyone answered it (`sayfirst trace` on
the suspended decision names its sequence):

```console
$ sayfirst evidence export --scope local --from 1 --to 15 --out quiet.json
local_check: confirmed
manifest: recomputes
chain: intact
coverage: complete
verification: intact
saved: quiet.json (15 entries)
```

The epoch `up` opened in this section is still open, so a range inside it is
`coverage: unknown` until the next `down` closes it.

`sayfirst evidence exports DIRECTORY` re-verifies every saved bundle with the contract
distribution alone, no daemon needed, and exits with the worst result among them. Here the first two cannot be concluded, so
the answer is `7`:

```console
$ sayfirst evidence exports .
bundle.json local 1..46 served:intact local:unverifiable
closed.json local 1..32 served:intact local:unverifiable
quiet.json local 1..15 served:intact local:confirmed
$ echo $?
7
```

The exit is `6` if any bundle holds a finding (a broken chain, a missing sequence, a gap
declared as a loss of records, a manifest that does not recompute, a rederivation
that differs), else `7` if any file is not a bundle or cannot be read, if a
bundle cannot be concluded, or if the directory holds no bundle, else `0`.
An export never writes over a file: naming one that exists is refused (`64`):

```console
$ sayfirst evidence export --scope local --from 1 --to 15 --out quiet.json
refusing to overwrite: quiet.json
$ echo $?
64
```

A new one is created readable by its owner only, whatever the umask: mode `0600`, or narrower
when the umask also removes the owner's own bits.

## 8. A control plane of your own

The quickstart is a convenience over one command, and everything it does can be
done by hand — which is what a deployment does, under its own supervisor:

```console
$ sayfirst-daemon serve --config /path/to/daemon.toml
serving per_user at /run/user/1000/sayfirst/daemon.sock (acl: checked)
```

`daemon.toml` names the mode, the policy file and the evidence directory, all
absolute; `~/.sayfirst/quickstart/daemon.toml` is a working example. Stop the
quickstart daemon first (`sayfirst-daemon down`), or give the copy an
`[evidence] path` and a `[socket] path` of its own: two daemons never share an
evidence directory (`decision_store_unusable`) nor an address (`socket_in_use`),
and the second refuses to start. Given a `[socket] path`, the daemon serves
there instead, and every client command takes the same path as `--socket`:

```console
$ sayfirst ask --capability process.spawn --socket /srv/sayfirst/daemon.sock
$ sayfirst instrument run --pack /srv/packs/own-pack --scope local --socket /srv/sayfirst/daemon.sock -- app.py
```

System mode — one daemon, several accounts admitted by a group — is described
in the control plane's `docs/deployment.md`. A system profile always names both
the socket and the account the daemon runs as (`--mode system --socket PATH
--daemon-user NAME`); neither is ever defaulted, because a default there would
let a profile written for one host verify the wrong thing on another.

A program can also compose the boundary by hand from the `sayfirst-boundary`
distribution instead of being launched by `instrument run`; the governed-agent
demonstration does exactly that, against this same daemon.
