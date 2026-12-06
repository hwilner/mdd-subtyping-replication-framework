"""Tests for per-finding replication-rate tabulation (issue #14 machinery).

Covers the tabulator's scoring definitions against planted ground truth,
the demo script's determinism and committed-output freshness, and the
scope labels that keep synthetic demo outputs from being read as MDD
findings.
"""

import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from loso_replication.combat import combat  # noqa: E402
from loso_replication.findings import FINDINGS  # noqa: E402
from loso_replication.loso import LosoReplicator  # noqa: E402
from loso_replication.replication_rates import (  # noqa: E402
    simulate_findings_benchmark,
    tabulate_replication_rates,
)

REPO_ROOT = Path(__file__).resolve().parents[1]
SCRIPT = REPO_ROOT / "scripts" / "run_replication_rates.py"
COMMITTED_DIR = REPO_ROOT / "reports" / "loso"
DEMO_FILES = (
    "replication_rates_demo.csv",
    "replication_rates_demo.md",
    "fig4_replication_rates_demo.svg",
    "fig4_replication_rates_demo_caption.md",
)
ALPHA = 0.05


@pytest.fixture(scope="module")
def demo_rates() -> pd.DataFrame:
    """Tabulated rates for the default-seed findings demo."""
    ds = simulate_findings_benchmark(seed=0)
    X_h = combat(ds.X, ds.sites)
    result = LosoReplicator(alpha=ALPHA).run(X_h, ds.y, ds.sites)
    return tabulate_replication_rates(result.folds, list(X_h.columns), ALPHA)


def test_tabulator_recovers_planted_ground_truth(demo_rates):
    """Planted replicable findings replicate; non-replicable ones mostly do not."""
    by_key = demo_rates.set_index("key")
    replicable = (
        "yan2019_dmn_pcc_hypo",
        "yan2019_dmn_seed_hypo",
        "mulders2015_sgcc_dmn_hyper",
        "kaiser2015_dmn_hypo",
        "tozzi2020_dlpfc_hypo",
    )
    for key in replicable:
        row = by_key.loc[key]
        assert row["n_train_significant"] == row["n_folds"] == 6
        assert row["replication_rate"] >= 0.8, (
            f"planted replicable finding {key} replicated at only "
            f"{row['replication_rate']}"
        )
        # Mean held-out effect must carry the registry direction.
        assert np.sign(row["mean_heldout_d"]) == row["expected_direction"]
    for key in ("kaiser2015_salience_hypo", "li2013_reho_dmn_altered"):
        row = by_key.loc[key]
        assert row["replication_rate"] <= 0.5, (
            f"planted non-replicable finding {key} replicated at "
            f"{row['replication_rate']}"
        )
    # The null finding may reach train significance in some fold by chance;
    # whatever happens must be counted, never dropped.
    null_row = by_key.loc["liu2013_alff_frontal_altered"]
    assert null_row["status"] == "evaluated"
    assert 0 <= null_row["n_train_significant"] <= 6


def test_tabulator_counts_are_internally_consistent(demo_rates):
    """replicated <= direction-consistent <= train-significant, per row."""
    for _, r in demo_rates.iterrows():
        assert r["n_replicated"] <= r["n_direction_consistent"]
        assert r["n_direction_consistent"] <= r["n_train_significant"]
        if r["n_train_significant"] > 0:
            assert r["replication_rate"] == pytest.approx(
                r["n_replicated"] / r["n_train_significant"]
            )
        else:
            assert pd.isna(r["replication_rate"])
    assert set(demo_rates["status"]) == {"evaluated"}
    assert list(demo_rates["key"]) == [f.key for f in FINDINGS]


def test_missing_feature_is_recorded_not_dropped():
    """A finding absent from the matrix appears as feature_absent."""
    ds = simulate_findings_benchmark(seed=0)
    keep = [c for c in ds.X.columns if c != "fc_dmn_pcc_mpfc"]
    X_h = combat(ds.X[keep], ds.sites)
    result = LosoReplicator(alpha=ALPHA).run(X_h, ds.y, ds.sites)
    rates = tabulate_replication_rates(result.folds, list(X_h.columns), ALPHA)
    row = rates.set_index("key").loc["yan2019_dmn_pcc_hypo"]
    assert row["status"] == "feature_absent"
    assert row["n_train_significant"] == 0
    assert pd.isna(row["replication_rate"])
    # The other seven findings are unaffected.
    assert (rates["status"] == "evaluated").sum() == len(FINDINGS) - 1


def test_misaligned_fold_arrays_are_refused():
    """A length mismatch between fold arrays and feature names must abort."""
    ds = simulate_findings_benchmark(seed=0)
    X_h = combat(ds.X, ds.sites)
    result = LosoReplicator(alpha=ALPHA).run(X_h, ds.y, ds.sites)
    with pytest.raises(ValueError, match="misaligned"):
        tabulate_replication_rates(result.folds, list(X_h.columns)[:-1], ALPHA)


def test_fold_result_exposes_train_p():
    """FoldResult carries per-feature training p-values for tabulation."""
    ds = simulate_findings_benchmark(seed=0)
    result = LosoReplicator(alpha=ALPHA).run(ds.X, ds.y, ds.sites)
    fold = result.folds[0]
    assert fold.train_p is not None
    assert fold.train_p.shape == fold.train_d.shape == fold.test_p.shape
    assert np.all((fold.train_p >= 0.0) & (fold.train_p <= 1.0))


def _run_script(*args: str) -> subprocess.CompletedProcess:
    """Run the demo tabulation script.

    Args:
        *args: Command-line arguments.

    Returns:
        subprocess.CompletedProcess: The finished process.
    """
    return subprocess.run(
        [sys.executable, str(SCRIPT), *args], capture_output=True, text=True
    )


def test_demo_script_deterministic(tmp_path):
    """Two runs into separate directories produce identical bytes."""
    out_a, out_b = tmp_path / "a", tmp_path / "b"
    for out in (out_a, out_b):
        proc = _run_script("--out-dir", str(out))
        assert proc.returncode == 0, proc.stderr
    for name in DEMO_FILES:
        assert (out_a / name).read_bytes() == (out_b / name).read_bytes()


def test_demo_outputs_scoped_and_captioned(tmp_path):
    """Every demo artifact is labeled synthetic; the figure parses."""
    proc = _run_script("--out-dir", str(tmp_path))
    assert proc.returncode == 0, proc.stderr
    md = (tmp_path / "replication_rates_demo.md").read_text()
    assert "not an MDD finding" in md
    assert "Table 4a" in md
    assert "Planted class" in md
    svg = (tmp_path / "fig4_replication_rates_demo.svg").read_text()
    ET.fromstring(svg)  # well-formed XML
    assert "<desc>" in svg and "not an MDD finding" in svg
    for f in FINDINGS:
        assert f.key in svg
    caption = (tmp_path / "fig4_replication_rates_demo_caption.md").read_text()
    assert "Figure 4" in caption and "issue #14" in caption


def test_committed_demo_outputs_fresh(tmp_path):
    """The committed demo outputs match regeneration exactly.

    Staleness guard analogous to tests/test_paper1_rendering.py: if the
    simulator, tabulator, or script change, the committed outputs must be
    regenerated in the same change, or this test fails.
    """
    proc = _run_script("--out-dir", str(tmp_path))
    assert proc.returncode == 0, proc.stderr
    for name in DEMO_FILES:
        committed = COMMITTED_DIR / name
        assert committed.exists(), f"{committed} missing"
        assert committed.read_bytes() == (tmp_path / name).read_bytes(), (
            f"{name} is stale; regenerate with `make rates-demo`"
        )
