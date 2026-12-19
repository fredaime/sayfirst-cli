<!-- SPDX-License-Identifier: Apache-2.0 -->
# Contributing

Thank you. This client belongs to one project, and the project has one contributing guide:
**[`CONTRIBUTING.md`](https://github.com/fredaime/sayfirst-control-plane/blob/main/CONTRIBUTING.md)
in the open control plane repository**. It is not copied here, for the reason article 0 of the
[constitution](https://github.com/fredaime/sayfirst-control-plane/blob/main/CONSTITUTION.md)
gives: another open repository adopts the project's documents by pointer, never by copy,
because a copy drifts.

## What holds in this repository

- **Sign off every commit** (`git commit -s`). Contributions are Apache-2.0 under the Developer
  Certificate of Origin, and `scripts/check_developer_certificate_of_origin.py` reads every
  commit of a pull request: it refuses a commit with no well-formed sign-off, and refuses a
  range it cannot read rather than reporting it as passing (article 15).
- **A change to a public contract starts as a request for comments**, an issue titled
  `RFC: …` on the control plane repository, not as a pull request here
  ([`GOVERNANCE.md`](GOVERNANCE.md)).
- **Run the gate before you push**: `scripts/gate.sh`, the same checks the public CI runs.
- **A vulnerability is never a public issue**: report it through GitHub's private
  vulnerability reporting on this repository ([`SECURITY.md`](SECURITY.md)).
- **To start**, the issues labelled
  [`good first issue`](https://github.com/fredaime/sayfirst-cli/issues?q=is%3Aissue+is%3Aopen+label%3A%22good+first+issue%22).
