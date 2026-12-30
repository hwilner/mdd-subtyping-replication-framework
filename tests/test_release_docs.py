"""Release-documentation and citation-metadata guards for issue #11."""

from __future__ import annotations

import re
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_citation_cff_has_required_release_metadata() -> None:
    """CITATION.cff carries release metadata without inventing identifiers."""
    citation = (ROOT / "CITATION.cff").read_text(encoding="utf-8")
    pyproject = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))

    assert "cff-version: 1.2.0" in citation
    assert "type: software" in citation
    assert "title: \"MDD Subtyping-with-Replication Framework\"" in citation
    assert "family-names: Wilner" in citation
    assert "given-names: Harel" in citation
    assert (
        "repository-code: "
        "\"https://github.com/hwilner/mdd-subtyping-replication-framework\""
    ) in citation
    assert "license: MIT" in citation
    assert f"version: \"{pyproject['project']['version']}\"" in citation
    assert "doi:" not in citation.lower(), "no DOI may be claimed before one exists"
    assert "placeholder" not in citation.lower()


def test_pyproject_publish_metadata_matches_repository() -> None:
    """Package metadata points users at the canonical repository pages."""
    pyproject = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    urls = pyproject["project"]["urls"]

    assert urls["Homepage"] == "https://github.com/hwilner/mdd-subtyping-replication-framework"
    assert urls["Repository"] == urls["Homepage"]
    assert urls["Issues"] == f"{urls['Homepage']}/issues"


def test_usage_guide_records_demo_real_data_and_release_contracts() -> None:
    """The usage guide covers each public path and labels the demo scope."""
    usage = (ROOT / "docs" / "USAGE.md").read_text(encoding="utf-8")

    for phrase in (
        "synthetic demonstration — not an MDD finding",
        "No real REST-meta-MDD Phase II result exists",
        "tagged code release remains deferred",
        "make benchmark-demo",
        "make folds-demo",
        "make diagnostics-demo",
        "make qc-demo",
        "make rates-demo",
        "make paper1-demo",
        "make check-repro",
        "make benchmark DATA_ROOT=/path/to/rest-meta-mdd",
        "CITATION.cff",
        "LICENSE",
        "docs/DATA_ACCESS.md",
        "docs/RESULTS.md",
    ):
        assert phrase in usage

    assert "Repeat the QC and diagnostics commands for `ALFF` and `ReHo`" in usage
    assert "may be committed only when they comply with the approved DUA terms" in usage


def test_readme_and_usage_links_resolve() -> None:
    """README advertises the release docs and local Markdown links resolve."""
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    usage_path = ROOT / "docs" / "USAGE.md"
    usage = usage_path.read_text(encoding="utf-8")

    assert "[Usage guide](docs/USAGE.md)" in readme
    assert "[Citation metadata](CITATION.cff)" in readme
    assert "Figures 2-3" in readme

    for match in re.finditer(r"\[[^\]]+\]\(([^)]+)\)", usage):
        target = match.group(1)
        if "://" in target or target.startswith("#"):
            continue
        path_part, _, _fragment = target.partition("#")
        assert (usage_path.parent / path_part).resolve().exists(), target
