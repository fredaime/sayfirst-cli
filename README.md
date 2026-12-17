<!-- SPDX-License-Identifier: Apache-2.0 -->
<div align="center">

# SayFirst

### Ask before you act.

**Open-source runtime governance for AI agents.**<br/>
Before an agent starts a process, opens a URL or opens a database, it asks a
local control plane, and gets **allow**, **deny** or **suspend until approved**
from a policy file you can read. `sayfirst` is the command that does the asking.

[![PyPI - sayfirst-cli](https://img.shields.io/pypi/v/sayfirst-cli.svg?label=PyPI%20sayfirst-cli)](https://pypi.org/project/sayfirst-cli/)
[![PyPI - sayfirst-control-plane](https://img.shields.io/pypi/v/sayfirst-control-plane.svg?label=PyPI%20sayfirst-control-plane)](https://pypi.org/project/sayfirst-control-plane/)
[![gate](https://github.com/fredaime/sayfirst-cli/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/fredaime/sayfirst-cli/actions/workflows/ci.yml)
[![Licence: Apache-2.0](https://img.shields.io/badge/licence-Apache--2.0-blue.svg)](https://github.com/fredaime/sayfirst-cli/blob/main/LICENSE)
[![Python versions](https://img.shields.io/pypi/pyversions/sayfirst-cli.svg)](https://pypi.org/project/sayfirst-cli/)
<br/>
[![Security audit of 0.3.3: 38 findings, 6 advisories published](https://img.shields.io/badge/audit%20of%200.3.3-38%20findings%20%C2%B7%206%20advisories-0366d6.svg)](#security-audited-in-the-open)

[Quickstart](#quickstart) ·
[How it works](#how-it-works) ·
[Security audit](#security-audited-in-the-open) ·
[Know the limits](#know-the-limits) ·
[The control plane](https://github.com/fredaime/sayfirst-control-plane)

[![The sayfirst 0.4.0 quickstart, recorded: an allow, a denial, a suspension and its approval, the export with coverage unknown, and could not ask](https://raw.githubusercontent.com/fredaime/sayfirst-control-plane/main/docs/demo/sayfirst.gif)](https://github.com/fredaime/sayfirst-control-plane/tree/main/docs/demo)

<sub>Every command shown was typed into a real shell, against 0.4.0 as it is
published on PyPI: <a href="https://github.com/fredaime/sayfirst-control-plane/tree/main/docs/demo">how the recording is made</a>.</sub>

</div>

> **Built for programs that ask, and plain about the ones that will not.**
> SayFirst governs a program that *calls* it: it is not a sandbox. In this
> version a governed program can approve its own suspension, and the offline
> check finds a record consistent with itself, not authentic or complete. Pair
> it with operating-system sandboxing for code you do not trust, and read
> [Know the limits](#know-the-limits) before you rely on it.

## Why SayFirst

Agents no longer only talk. They start processes, call APIs and write to
databases. A prompt can ask a model to behave; it cannot give you an answer you
can read back afterwards. SayFirst takes the decision out of the model and puts
it where a person can see it.

| | |
|---|---|
| **A policy, not a prompt** | The rules live in one TOML file a person can read and diff. Change one word, `allow` to `deny`, and the next question gets the new answer. Nothing restarts. |
| **No code to change** | `sayfirst instrument run` puts the question in front of a program that was never written for it, for the calls a pack names: today `subprocess.Popen`, `urllib.request.urlopen` and `sqlite3.connect`. |
| **A person, when it matters** | A `suspend` rule parks the request until someone approves or rejects it, once, before a deadline the policy sets. That holds for a program that behaves as asked: in this version a governed program can approve its own wait. |
| **A record, afterwards** | Every decision is kept, with a hash-chained record beside it that can be exported and checked offline for consistency. |
| **Local by design** | One daemon, one Unix socket. No cloud account, no token, no open port, and no third-party runtime dependency. The kernel says who is asking. |
| **Closed when in doubt** | When the control plane cannot be asked, a governed effect does not happen, and that is reported as « could not ask »: never as a denial, never as an allow. |
| **Audited in the open** | A security audit of 0.3.3, with 38 findings: six advisories are published, 0.4.0 is its first round of fixes, and its three most serious open limits are stated. See [Security](#security-audited-in-the-open). |

## Quickstart

Three commands. You need [uv](https://docs.astral.sh/uv/) and Python 3.12 to
3.14, on Linux or macOS.

```console
$ uv tool install sayfirst
$ sayfirst-daemon up --quickstart
$ sayfirst instrument run --pack subprocess --scope local -- python3 my_agent.py
```

The first installs [`sayfirst`](https://pypi.org/project/sayfirst/), the
product whole: the client (`sayfirst`), the daemon (`sayfirst-daemon`) and the
daemon's operator surface (`sayfirstd`), in one tool environment. The second
writes a readable starter policy and a per-user configuration under
`~/.sayfirst/quickstart/` **if they are not there**, starts the real daemon in
the background, and says « ready » only once that daemon has answered. The third
runs a program you already have, under the `python3` you named, with every
process it starts through `subprocess` asked about first:

```console
$ sayfirst-daemon up --quickstart
SayFirst Control Plane ready
mode: per_user
socket: /run/user/1000/sayfirst/daemon.sock
policy: ~/.sayfirst/quickstart/policy.toml
evidence: ~/.sayfirst/quickstart/evidence
integrity grade: observability (the caller can write the store; the chain detects accidental corruption only)
…
$ sayfirst instrument run --pack subprocess --scope local -- python3 my_agent.py
hello
```

**The policy is a file you edit**: `~/.sayfirst/quickstart/policy.toml`. This is
the first rule the quickstart writes, for your own account (here `alice`):

```toml
[[rule]]
id = "local-processes-run"
capability = "process.spawn"
scope = "local"
principals = ["user:alice"]
outcome = "allow"
reason = "starting a local process is allowed on this machine"
```

Change `outcome`, save, and run the same command again. The daemon reads the
file when it decides, so nothing is restarted — and running `up --quickstart`
again never writes over it.

| The policy says | What happens to the program | Exit code |
|---|---|---|
| `"allow"` | It runs. | the program's own |
| `"deny"` | It stops before the process starts: `Denied`, with a reason code and the decision's reference. | `1` |
| `"suspend"` | The run stops with `Suspended`, and the request waits. `sayfirst approvals approve` ends the wait, and the next run goes through, once. | `5` |
| *(daemon stopped)* | The effect does not happen: `CouldNotAsk`, never a denial. | `4` |

```console
$ sayfirstd status            # what the daemon says about itself
$ sayfirst instrument verify --pack subprocess --scope local -- python3 my_agent.py
$ sayfirst-daemon down        # stops the daemon `up` started, and only that one
```

[`QUICKSTART.md`](https://github.com/fredaime/sayfirst-cli/blob/main/QUICKSTART.md) walks all of it — allow, deny, a suspension and
a person's answer, the check, the chain read back and exported — and every
command on that page that shows an answer was run against 0.4.0 from PyPI, in
that order, before it was written down.

<details>
<summary><b>Where things are, and what the index holds</b></summary>

Nothing in the three commands is told where anything is. A per-user daemon given no
address serves at `$XDG_RUNTIME_DIR/sayfirst/daemon.sock` (`~/.sayfirst/run/`
where there is no runtime directory), and a client given no `--socket` looks at
that one name — it searches for nothing, and it still verifies that whoever
answers is your own account's process before it sends a byte. `--pack
subprocess` is an **instrumentation pack**, not a policy: it says which calls
are asked about, and the daemon's policy says what the answer is.

Everything the three commands above need is on the Python index: `sayfirst`,
which installs no code of its own and pins the rest at its own version;
`sayfirst-cli`, the `sayfirst-contract` it speaks and the `sayfirst-boundary` a
governed program holds its grants in; and the control plane's
`sayfirst-control-plane` and `sayfirstd`. The first command installs all six
and builds nothing. The index holds 0.4.0, and so does this tree. The 0.4.0 client speaks
contract generation 2 only and needs a daemon of 0.4.0 (a daemon of 0.3.3
answers it « could not ask »). A checkout builds the same
thing — the quickstart's first section gives the three lines.

If the three commands are already installed as the tool `sayfirst-cli`, the
first command fails: `uv` refuses to write a command another tool already owns.
Run `sayfirst-daemon down`, then `uv tool uninstall sayfirst-cli`, then install
again.

Installed on its own, with `uv tool install sayfirst-cli`, the client brings
three distributions and no more: the command, the contract it speaks, and the
boundary in which a governed program holds its grant. Never a web framework,
never a database layer — article 14's direction of dependency, measured on a
real install by `scripts/check_dependency_closure.py` rather than promised here.

</details>

## How it works

A governed program puts one question to a local control plane before it does
anything that matters: *may I do this, with these arguments, as this account?*

```mermaid
flowchart LR
    P[your program<br/>+ sayfirst-boundary] -- "ask: capability, scope, digest" --> D[(sayfirst-daemon<br/>policy.toml · evidence chain)]
    D -- "allow · deny · suspend" --> P
    H[a person<br/>sayfirst approvals approve] -- "one act, once" --> D
    V[anyone, offline<br/>sayfirst evidence exports] -. "verify the chain" .-> D
```

- The daemon answers **allow**, **deny** or **suspend** — from a policy file a
  person can read, over a Unix socket that tells it who is asking from the
  kernel's own credentials. No URL, no token, nothing to leak (article 6).
- **The program never decides.** It asks, and it does only what was allowed:
  the boundary (`sayfirst-boundary`) holds the grant a policy allow serves, for the run;
  an allow that a person's approval produced carries no grant — it runs the act
  once, and the same act asked again waits under a new approval.
- **A suspension is a wait.** `sayfirst approvals approve` ends it once, the
  deadline comes from the policy, and a rejection stands until that deadline, or
  until the daemon restarts.
- **Every decision leaves a record**, and `sayfirst evidence export` saves a
  bundle a third party verifies offline, with the contract alone.
- **The evidence is honest about itself.** An export of an epoch the daemon has
  not closed verifies « coverage unknown » rather than pretending, and a
  decision a person granted re-derives as « unverifiable », because a policy
  file cannot re-derive a human act. « Confirmed » means a bundle is consistent
  with itself, not that it is authentic or complete: no key and no signature are
  involved, so a fabricated bundle can be confirmed.

## Security: audited, in the open

A tool that governs agents has to survive an agent that turns against it. So
SayFirst was attacked on purpose. What the six advisories fixed is named here,
and so are the three most serious limits that are not fixed.

**In December 2026 the maintainer ran an adversarial security audit of release
0.3.3 with Claude Mythos 5.2, used under Anthropic's Cyber Verification
Program (CVP).**

| | |
|---|---|
| **Scope** | Both repositories and the ten packages of 0.3.3 as published on PyPI, on seven axes: the daemon process and identity, the request surface, decision semantics, evidence, instrumentation, the clients and the human approval path, and the supply chain. |
| **Adversary** | The one the audit took: a governed program that is hostile or has been manipulated — an agent hit by a prompt injection — and that still calls the boundary. |
| **Method** | Read-only, in a sandbox. Every finding is anchored in the code, and the serious ones were reproduced against real daemons, in per-user mode and, for several, in system mode with separate accounts. |
| **Result** | 38 findings, 3 of them rated high by the audit. |

**What was done with it.** Release 0.4.0 is the first round of fixes. Six
advisories are published, each with a CVE requested:

| Advisory | What was wrong in 0.3.3 |
|---|---|
| [GHSA-w6cc-48qr-jcm7](https://github.com/fredaime/sayfirst-cli/security/advisories/GHSA-w6cc-48qr-jcm7) | Evidence checks could exit with « could not check » or success for a falsified or unreadable bundle. |
| [GHSA-gp99-mxqr-rcvx](https://github.com/fredaime/sayfirst-cli/security/advisories/GHSA-gp99-mxqr-rcvx) | `sayfirst instrument verify` could import code from the working directory or the script's directory. |
| [GHSA-39m7-w92c-vvrj](https://github.com/fredaime/sayfirst-cli/security/advisories/GHSA-39m7-w92c-vvrj) | Terminal output could be rewritten by control and bidirectional characters from the daemon or a bundle. |
| [GHSA-cp2p-qxmc-vvqh](https://github.com/fredaime/sayfirst-control-plane/security/advisories/GHSA-cp2p-qxmc-vvqh) | An allowed decision could be missing from the evidence chain without a declared gap. |
| [GHSA-575h-27mg-r5hq](https://github.com/fredaime/sayfirst-control-plane/security/advisories/GHSA-575h-27mg-r5hq) | A corrupted line of the evidence chain silently stopped evidence recording. |
| [GHSA-276v-33rg-9w5j](https://github.com/fredaime/sayfirst-control-plane/security/advisories/GHSA-276v-33rg-9w5j) | Approvals did not show what they approve. The fix is partial, and the advisory says what remains. |

- **Each batch of fixes was reviewed before it was accepted.** The fixes were
  written by AI agents under the maintainer's direction, and a separate AI
  reviewer read each batch adversarially and could refuse it. Several batches
  were refused more than once before they were accepted. Every arbitration was
  the maintainer's decision, and each fix ships with its regression tests. [`CHANGELOG.md`](https://github.com/fredaime/sayfirst-cli/blob/main/CHANGELOG.md) names every change.
- **The three findings the audit rated high are not fixed yet, and they are not hidden.** They
  are limits of the design in this version: a governed program can approve its own
  suspension, a hostile program can forge the verdict of `instrument verify`,
  and a fabricated evidence bundle can pass the offline check.
  [Know the limits](#know-the-limits) and [`SECURITY.md`](https://github.com/fredaime/sayfirst-cli/blob/main/SECURITY.md) state
  each of them. Separating the one who asks from the one who approves is
  planned, with no date; no date is given for the other two. Other findings
  are open too: the report stays private until they are fixed, and
  `CHANGELOG.md` names every fix as it ships.
- **Releases can be verified.** Every file of 0.4.0 that this repository
  publishes on PyPI (`sayfirst-cli` and `sayfirst`, a wheel and a source
  distribution each) comes from GitHub Actions by trusted publishing, with no
  long-lived token, and carries a signed attestation of the workflow that built
  it:

  ```console
  $ uvx pypi-attestations verify pypi --repository https://github.com/fredaime/sayfirst-cli pypi:sayfirst_cli-0.4.0-py3-none-any.whl
  OK: sayfirst_cli-0.4.0-py3-none-any.whl
  ```

- **Found something?** Report it through
  [GitHub's private vulnerability reporting](https://github.com/fredaime/sayfirst-cli/security/advisories/new),
  never in a public issue. [`SECURITY.md`](https://github.com/fredaime/sayfirst-cli/blob/main/SECURITY.md) says how.

The audit is the maintainer's own work. Anthropic has not reviewed, certified,
endorsed or sponsored SayFirst, and the project is not affiliated with Anthropic. An audit lowers risk; it does not prove that no
vulnerability is left.

## Know the limits

This section is the product's spine, not a footnote.

- **A deployment of this version is graded `observability`.** The governed
  program can write or replace the evidence store, so the record it keeps is
  one that program could have forged — or `unverified`, which claims nothing.
  **At neither grade is any claim of proof or of tamper detection made.**
  Article 7 defines a third grade, `evidence`, which no deployment of this
  version reaches. This client displays the grade it was given and never
  computes a second one.
- **Nothing here confines anything.** A program that does not call the boundary
  is not governed; pair the system with operating-system sandboxing for code you
  do not trust ([`SECURITY.md`](https://github.com/fredaime/sayfirst-cli/blob/main/SECURITY.md)).
- **`instrument verify` vouches for a cooperative program only.** A hostile
  program can forge its verdict, so `governed` is not proof about a program you
  do not trust.
- **`confirmed` is not « authentic » and not « complete ».** An offline check of
  a bundle (`evidence audit --file`, `exports`) uses no key and no signature: it
  says the bundle is consistent with itself, and a fabricated bundle can be
  `confirmed` with `coverage: complete`, and entries removed from the end of a
  chain are not noticed.
- **Per-user mode is not a person in the loop against a hostile program.** The
  program shares the daemon's user id, so it can edit its policy and approve its
  own suspensions; no deployment this version provides prevents the latter.
- **Two waits of one capability differ only by who asked and by a digest.**
  `approvals show` names the capability, the scope, who asked, the rule and the
  digest of the arguments, never the arguments themselves; nothing lists the
  waits in progress and `approve` asks for no confirmation, so approving the
  right wait rests on reading that digest.
- **`instrument run` can fail open, and that is why `verify` exists.** An effect
  the interposition does not reach runs unasked — a decision never taken, not a
  denial overridden. `verify` exits `6`, a finding of this client's own and not
  a verdict of the plane, when an effect of a named kind was attempted with no
  decision before it. It exits `7`, never `0`, when it could not conclude: for
  a path the run never walked (`not-exercised`), and for an effect that reached
  the world through an event the pack lists but does not interpose (`os.system`
  under the `subprocess` pack, say), which it counts as `unjudged` and lets
  through. A call that reaches the world with no such event is neither interposed nor counted.
- **A gate can come back *reduced*.** Where the contract cannot be built, the
  gate names, counts and prints every check it did not run, and exits `75`. A
  reduced run is not a pass and never renders as one.

## What you get — three directions

A client of this control plane does **three** things, and this repository ships
all three. `sayfirst --help` is the claim kept in the dispatch itself; it names
`ask`, `trace`, `explain`, `evidence`, `approvals`, `instrument` and `packs`.

**Before an effect, it asks.** One question — a capability, a scope, optionally
a digest of the arguments — put to the daemon over a socket whose peer it
verified, and one answer rendered as it was given: allow, deny or suspend, and
"could not ask" when the daemon could not be reached. That is `sayfirst ask`.

**It puts the boundary in front of somebody else's program.** `sayfirst
instrument run --pack PACK … -- <program>` runs a program with the named effects
asked about first, reversibly and writing nothing anywhere; a program spelled
`python3 app.py` (or `python app.py` inside an activated environment) is
handed, whole command and all, to the interpreter that was named, so it keeps
its own environment's dependencies; `instrument verify` runs it again under the
interpreter's own audit hook and checks, from that and the scope's evidence
chain alone, that every effect of a named kind was preceded by a decision — a
verdict that holds for a cooperative program only, since a hostile one can forge
it;
`instrument apply` is reserved for the committed code modification and refuses,
saying so. `sayfirst packs list` prints the packs this
distribution ships — `database`, `http-client`, `subprocess` — each of which
`--pack` takes by that name, while a pack of your own is a directory spelled
with a separator, `--pack ./own-pack` ([`docs/PACKS.md`](https://github.com/fredaime/sayfirst-cli/blob/main/docs/PACKS.md)). A program whose effects are
not library calls composes the boundary by hand from `sayfirst-boundary`.

**Afterwards, it reads and verifies.** `sayfirst trace` reads back one decision
and follows it into the evidence that holds it; `explain` renders the reason the
control plane gave — the rule it applied, the policy version it ran under — and
adds none of its own. `evidence history` pages a scope, `audit` puts the served
verdict beside a local check and names a finding wherever the two disagree,
`export` saves a bundle and `exports` re-verifies every one in a directory. Each
read *from the daemon* names its scope (`--scope`); the two offline checks name
a path and refuse `--scope`, because the file says which scope it holds
([`docs/EVIDENCE-SURFACE.md`](https://github.com/fredaime/sayfirst-cli/blob/main/docs/EVIDENCE-SURFACE.md)).

**And a person ends a wait.** `sayfirst approvals show` reads where a suspended
request stands: what it waits on (the capability, the scope, who asked, the rule
and the digest of the arguments), its state, when it was asked, when it ends, and once a person has
acted, when and why. `approve` and `reject` end it exactly once, with an optional
`--reason` — one person's act, nothing that counts signatures (article 12).

<details>
<summary><b>The exit codes, all of them</b></summary>

`0` allow, `1` deny, `5` suspend, `3` the request was refused, `4` the control
plane could not be asked — because article 1 requires that "denied" and "could
not ask" never read as each other. A caller branching on a single non-zero exit
would read an unreachable daemon as a refusal; the codes exist so that it
cannot. `instrument run` ends with the program's own status — except when the
program does not handle an outcome the boundary raised in it, and then it ends
with that outcome's code (`1`, `5`, `3` or `4`) rather than the interpreter's
`1`, which would read every one of them as a denial. `trace`, `explain` and
`evidence history` exit `0` on a read, whatever the record said. The checks —
`evidence audit`, `export`, `exports` and `instrument verify` — carry the local
check's own result instead: `0` when it holds, `6` for a finding, `7` when it
could not conclude, the
ordinary answer for a bundle from an open epoch (so `sayfirst evidence export &&
…` is not how to script one). A finding is a broken chain, a sequence missing
without a declaration, a gap the plane declared as a loss of records (reason
`dropped`, `torn`, `unflushed`, or one this client does not know) inside the range
checked, a manifest that does not recompute, or a rederivation that differs; it
outranks a `7` found in the same bundle (`export`, `exports`, `audit --file`) or
in the same range (`audit --scope`). A gap declared `purged` is retention by
decision: it is shown (`gap:`) and fails nothing, and a gap outside the range
checked, before `--from` or after `--to`, is shown and counts for nothing. `exports` also answers `7` for a file that is not a bundle or cannot
be read, and for a directory that holds no bundle;
like every read, they answer `3` or `4` when the plane refused them or could not
be asked.

One request is refused by the client before it is sent, and exits `3`. When
`SUDO_USER` (or `DOAS_USER`, which is read only when `SUDO_USER` is empty or
unset) holds a name that is not UTF-8 or is longer than 256 bytes, `ask` refuses
locally as `delegation_invalid` with `verified: false`, and nothing is sent.
Nothing was asked of the daemon, which is why it is not a « could not ask »
(`4`) — but the request can never be accepted, so retrying cannot help, and it
gets the exit `3` and the `delegation_invalid` code that a daemon gives a
request it refuses. A misused invocation is `64`, and so is `sayfirst ask --help`: a help request is
not an answer, and `0` is the code that means « go ahead ». A usage error is `2`
everywhere, and an abbreviated option (`--cap` for `--capability`) is one.

</details>

## Architecture

| Repository | What it is | Distributions |
|---|---|---|
| [`sayfirst-control-plane`](https://github.com/fredaime/sayfirst-control-plane) | the daemon, the contract, the boundary, the policy format, the evidence chain | the daemon and its operator surface, `sayfirst-contract`, `sayfirst-boundary`, and the stub, conformance and testing kits |
| [`sayfirst-cli`](https://github.com/fredaime/sayfirst-cli) | this repository: the `sayfirst` command — ask, trace, explain, evidence, approvals, instrument, packs | `sayfirst-cli`, and `sayfirst`, the product installed whole |
| [`sayfirst-governed-agent-demo`](https://github.com/fredaime/sayfirst-governed-agent-demo) | a LangGraph agent governed node by node — the demonstrator, not a product | none; it is cloned and run |

Inside this one: the command tree and its seven verbs (`src/sayfirst_cli/`), the
instrumentation engine with its three packs, and the offline verifier that reads
the contract's canonicalization, recipe and vectors — no line of server code.

**Where the line falls.** The control plane's repository keeps the operator
surface that inspects its own daemon, `sayfirstd` — today `status`, `whoami`,
`plugins list` and `conformance replay`. `trace`, `explain` and
`evidence {audit,history,exports,export}` are this client's: they read the
decisions and evidence the plane supplied.
[`docs/PARTITION.md`](https://github.com/fredaime/sayfirst-cli/blob/main/docs/PARTITION.md) says it command by command, and names
the questions it does not close.

**What arrived by copy: nothing.** [`docs/PROVENANCE.md`](https://github.com/fredaime/sayfirst-cli/blob/main/docs/PROVENANCE.md)
carries an empty table and says why that is the answer rather than an omission:
the transport this client speaks — a Unix socket, the identity read from the
peer credential the kernel reports — exists in no other tree to copy.

**The name.** The product and the command are `sayfirst`, decided by the operator
on 2026-09-04. This repository claims the distribution `sayfirst-cli`, the import
package `sayfirst_cli` and the console script `sayfirst`; the control plane's
operator surface takes the daemon's own form of the name instead, and
`tests/test_decided_name.py` holds the name as a word.

## The gate, the guards, and contributing

`scripts/gate.sh` is the whole gate in one command: format, lint, tests, and the
guard that installs this distribution into an empty environment and reads back
everything that arrived with it. What a contributor runs is what decides a merge,
bar the sign-off check below, which reads a range only a pull request has. The
contract is built from a checkout of the control plane's repository, at the tag
this client pins:

```console
$ SAYFIRST_CONTRACT_SOURCE=../sayfirst-control-plane SAYFIRST_CONTRACT_REF=v0.4.0 ./scripts/gate.sh
```

The workflow does the same and carries no credential of any kind: a fork can
build, test and contribute with nothing but this repository and a public clone
(article 16). Guards hold the rest — every published sentence sends a reader
somewhere they can go (`tests/test_public_vocabulary.py`), every reader-facing
link resolves (`tests/test_pointers_survive_publication.py`), every file names its
licence (`tests/test_spdx_identifiers.py`), and the command surface stays on this
side of the partition (`tests/test_partition_boundary.py`).

Contributions are Apache-2.0 under the Developer Certificate of Origin, read on
every pull request by `scripts/check_developer_certificate_of_origin.py`, which
refuses a commit with no well-formed sign-off and refuses a range it cannot read
rather than reporting it as passing (article 15). The control plane's
[`CONSTITUTION.md`](https://github.com/fredaime/sayfirst-control-plane/blob/main/CONSTITUTION.md)
binds this repository too, adopted **by pointer, never by copy, because a copy
drifts** (article 0); that repository also carries the project's
[`CONTRIBUTING.md`](https://github.com/fredaime/sayfirst-control-plane/blob/main/CONTRIBUTING.md),
its [`GOVERNANCE.md`](https://github.com/fredaime/sayfirst-control-plane/blob/main/GOVERNANCE.md)
and the one marks policy, which [`TRADEMARKS.md`](https://github.com/fredaime/sayfirst-cli/blob/main/TRADEMARKS.md) points at rather
than copies. Here: [`SECURITY.md`](https://github.com/fredaime/sayfirst-cli/blob/main/SECURITY.md) — report a vulnerability through
GitHub's private reporting, never a public issue — [`LICENSE`](https://github.com/fredaime/sayfirst-cli/blob/main/LICENSE),
[`NOTICE`](https://github.com/fredaime/sayfirst-cli/blob/main/NOTICE) and [`CHANGELOG.md`](https://github.com/fredaime/sayfirst-cli/blob/main/CHANGELOG.md).

## Status

**0.2.0 is the first public release**, 2026-09-17. 0.4.0 is the
latest one, and the first after the security audit; 0.3.3 and the releases
before it are on the index and receive no security fixes (see
[`SECURITY.md`](https://github.com/fredaime/sayfirst-cli/blob/main/SECURITY.md)).
What is *not* here is named too, because a surface a reader assumes is an
overclaim: `connect`, `profile`, `whoami`, `integrate` and `version` are in
[`docs/PARTITION.md`](https://github.com/fredaime/sayfirst-cli/blob/main/docs/PARTITION.md) and none of them exists here.

Next, and only what a document in this tree already says: the `evidence` grade of
article 7, which the control plane must reach first; the open questions of the
partition, including which side answers `whoami`; and `instrument apply`, which
keeps the name of the committed code modification and refuses until that mode
exists. [`CHANGELOG.md`](https://github.com/fredaime/sayfirst-cli/blob/main/CHANGELOG.md) names each one as it lands.

<div align="center">

**If SayFirst is useful to you, a star helps other people find it.**

</div>
