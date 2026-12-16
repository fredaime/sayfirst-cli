# SPDX-License-Identifier: Apache-2.0
"""The version `SECURITY.md` and `README.md` name as current is the one this tree releases.

Both documents ship in the source distribution, and a security policy that names a
version no longer the latest tells a reader to run something unsupported. The reader
of the tree's version is the one the changelog guard and the release workflow use, so
the three agree about it. At 0.4.1 this fails until both documents are updated.

It needs no contract package, so it speaks in a reduced run too.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

REPOSITORY = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(REPOSITORY / "scripts"))

from release_version import release_version  # noqa: E402

VERSION = r"(\d+\.\d+\.\d+)"
#: Each document, and the sentence in it that names the current release.
SENTENCES = {
    "SECURITY.md": re.compile(r"Supported for security fixes: " + VERSION),
    "README.md": re.compile(r"\b" + VERSION + r" is the\s+latest one"),
}
INDEX_HOLDS = re.compile(r"The index holds " + VERSION)


def named(text: str, sentence: re.Pattern[str]) -> str | None:
    found = sentence.search(text)
    return found.group(1) if found else None


def test_the_documents_name_the_version_this_tree_releases() -> None:
    wanted = release_version(REPOSITORY)
    for name, sentence in SENTENCES.items():
        text = (REPOSITORY / name).read_text(encoding="utf-8")
        assert named(text, sentence) == wanted, f"{name} must name {wanted} as current"
    readme = (REPOSITORY / "README.md").read_text(encoding="utf-8")
    assert named(readme, INDEX_HOLDS) == wanted, f"README.md must say the index holds {wanted}"


def test_a_document_naming_an_older_version_is_caught() -> None:
    """WATCHED FIRING."""
    older = "Supported for security fixes: 0.3.3**, the release"
    assert named(older, SENTENCES["SECURITY.md"]) == "0.3.3"
    assert named("0.3.3 is the\nlatest one", SENTENCES["README.md"]) == "0.3.3"


def test_a_document_that_names_nothing_is_caught() -> None:
    """WATCHED FIRING: a rewording that drops the sentence is red, not silently green."""
    assert named("No version here.", SENTENCES["SECURITY.md"]) is None
    assert named("No version here.", SENTENCES["README.md"]) is None
