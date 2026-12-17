<!-- SPDX-License-Identifier: Apache-2.0 -->
<div align="center">

# SayFirst (`sayfirst`)

### Ask before you act.

**Open-source runtime governance for AI agents: a local control plane a
program asks before an effect, an approval for what waits (which a governed
program can give itself in every deployment this version provides), and
evidence that an offline check finds consistent with itself, not authentic or
complete.**

[![PyPI - sayfirst](https://img.shields.io/pypi/v/sayfirst.svg?label=PyPI%20sayfirst)](https://pypi.org/project/sayfirst/)
[![PyPI - sayfirst-cli](https://img.shields.io/pypi/v/sayfirst-cli.svg?label=PyPI%20sayfirst-cli)](https://pypi.org/project/sayfirst-cli/)
[![PyPI - sayfirst-control-plane](https://img.shields.io/pypi/v/sayfirst-control-plane.svg?label=PyPI%20sayfirst-control-plane)](https://pypi.org/project/sayfirst-control-plane/)
[![Licence: Apache-2.0](https://img.shields.io/badge/licence-Apache--2.0-blue.svg)](https://github.com/fredaime/sayfirst-cli/blob/main/LICENSE)
<br/>
[![Security audit of 0.3.3: 38 findings, 6 advisories published](https://img.shields.io/badge/audit%20of%200.3.3-38%20findings%20%C2%B7%206%20advisories-0366d6.svg)](https://github.com/fredaime/sayfirst-cli#security-audited-in-the-open)

**Links:** [`sayfirst-cli` on GitHub](https://github.com/fredaime/sayfirst-cli) ·
[`sayfirst-cli` on PyPI](https://pypi.org/project/sayfirst-cli/) ·
[control plane on GitHub](https://github.com/fredaime/sayfirst-control-plane) ·
[control plane on PyPI](https://pypi.org/project/sayfirst-control-plane/)

</div>

## One line, the whole product

```console
$ uv tool install sayfirst
```

This distribution is the product, installed whole. It installs no code of its
own: it depends on the three distributions that carry the three commands, each
at this same version, and names those commands so that one install exposes
them. The one line brings six distributions and three commands, and builds
nothing:

| Command | What it is | The distribution that owns it |
|---|---|---|
| `sayfirst` | the product client: ask, trace, explain, evidence, approvals, instrument, packs | `sayfirst-cli` |
| `sayfirst-daemon` | the control plane's daemon: `serve`, `up --quickstart`, `down` | `sayfirst-control-plane` |
| `sayfirstd` | the daemon's operator surface: `status`, `whoami`, `plugins`, `conformance` | `sayfirstd` |

You need [uv](https://docs.astral.sh/uv/) and Python 3.12 to 3.14, on Linux or
macOS.

## Three commands to a governed program

```console
$ uv tool install sayfirst
$ sayfirst-daemon up --quickstart
$ sayfirst instrument run --pack subprocess --scope local -- python3 my_agent.py
```

The second command writes a readable starter policy and a per-user
configuration under `~/.sayfirst/quickstart/` if they are not there, starts the
real daemon in the background, and says « ready » only once that daemon has
answered. The third runs a program you already have, under the `python3` you
named, with every process it starts through `subprocess` asked about first. The
policy is a file you edit, and the daemon reads it when it decides, so changing
one word, `allow` to `deny`, changes the next answer without a restart.

```console
$ sayfirst-daemon up --quickstart
SayFirst Control Plane ready
mode: per_user
…
$ sayfirst instrument run --pack subprocess --scope local -- python3 my_agent.py
hello
$ sayfirst-daemon down
SayFirst Control Plane stopped (pid …)
policy and evidence are kept under ~/.sayfirst/quickstart
```

The client's [`QUICKSTART.md`](https://github.com/fredaime/sayfirst-cli/blob/main/QUICKSTART.md)
walks all of it, from this install on: an allow, a denial, a suspension
and a person's answer, the check, and the evidence read back and exported. Each
command is documented where it is declared.

## What the product does

- **Before an effect, it asks.** A program puts one question to a local daemon
  over a Unix socket, and gets **allow**, **deny** or **suspend until
  approved**, from a policy file a person can read. No cloud account, no token,
  no open port.
- **When the daemon cannot be asked, a governed effect does not happen**, and that is
  reported as « could not ask » (exit `4`), never as a denial and never as an
  allow.
- **A person can end a wait.** `sayfirst approvals approve` or `reject` ends a
  suspension once.
- **Every decision leaves a record**, and `sayfirst evidence export` saves a
  bundle that anyone can check offline, with the contract alone.

SayFirst is not a sandbox: it governs a program that calls it. Read
[what it does not establish](https://github.com/fredaime/sayfirst-cli#know-the-limits)
before you rely on it.

## Security

In December 2026 the maintainer ran a security audit of release 0.3.3 with
Claude Mythos 5.2, under Anthropic's Cyber Verification Program (CVP). It
found 38 findings, 3 of them rated high, and six advisories are published.
Release 0.4.0 is the first round of fixes. The audit is the maintainer's own
work: Anthropic has not reviewed, certified, endorsed or sponsored SayFirst,
and the project is not affiliated with Anthropic. The advisories, what 0.4.0
fixed and the three most serious limits still open are on the
[client's page](https://github.com/fredaime/sayfirst-cli#security-audited-in-the-open)
and in its
[`SECURITY.md`](https://github.com/fredaime/sayfirst-cli/blob/main/SECURITY.md).

## What it is not

- **Not the client alone.** A program that only asks, reads and verifies needs
  `sayfirst-cli`, which brings the contract and the boundary and never the
  daemon. This distribution brings the daemon on purpose.
- **Not where the details live.** This page summarises; what the product
  does, and does not do, is documented in full on the pages of the
  distributions above.

## Coming from the three-package install

Earlier quickstart pages, those of 0.3.3 and 0.4.0 included, installed the same
three commands as one tool named `sayfirst-cli`. `uv` refuses to write a command another tool
already owns, so stop the quickstart daemon, if `up` started one, and remove
the tool first. If the three commands were installed as three tools instead,
all three have to go, and the second line is
`uv tool uninstall sayfirst-cli sayfirst-control-plane sayfirstd`.

```console
$ sayfirst-daemon down
$ uv tool uninstall sayfirst-cli
$ uv tool install sayfirst
```

Otherwise `uv` refuses to write the three commands:

```console
$ uv tool install sayfirst
…
error: Executables already exist: sayfirst, sayfirst-daemon, sayfirstd (use `--force` to overwrite)
```

None of these lines removes the policy, the configuration or the evidence
under `~/.sayfirst/quickstart`: they are kept, and the next
`sayfirst-daemon up --quickstart` finds them.

`uv`'s refusal offers `--force`. It installs this tool over the old one and
leaves the old one installed; removing `sayfirst-cli` afterwards removes the
three commands again, and `uv tool install --reinstall sayfirst` puts them back.

## Removing it

Stop the quickstart daemon first, if `up` started one. Once the commands are
gone, nothing is left to stop it with:

```console
$ sayfirst-daemon down
```

Then, as a tool, remove the tool: `uv tool uninstall sayfirst`. In an
environment of your own, remove the product whole, since this distribution and
the three it depends on each declare the commands:

```console
$ pip uninstall sayfirst sayfirst-cli sayfirst-control-plane sayfirstd sayfirst-contract sayfirst-boundary
```

Removing `sayfirst` alone from such an environment removes the three commands
and leaves the distributions that own them installed, without their commands.
`pip install --force-reinstall --no-deps` of an owner puts its command back.
