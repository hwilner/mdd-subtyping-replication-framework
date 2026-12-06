"""Per-finding replication-rate tabulation (issue #14 machinery).

The LOSO benchmark scores the whole effect map per fold
(:mod:`loso_replication.loso`); this module re-slices the same fold results
**per published finding** from the registry
(:mod:`loso_replication.findings`), which is the unit the Paper 1
replication table (docs/RESULTS.md Table 4) is organized by.

Pre-registered scoring definitions (also stated in docs/METHODS.md):

- a fold is **train-significant** for a finding when the finding's feature
  reaches ``p < alpha`` on the training sites of that fold;
- a train-significant fold is **direction-consistent** when the held-out
  Cohen's d has the registry's expected direction;
- a train-significant fold is **replicated** when it is direction-consistent
  AND the held-out effect is nominally significant (``p < alpha``);
- **replication rate** = replicated folds / train-significant folds. Folds
  where the finding never reaches train significance are not errors — a
  finding that is undetectable from N-1 sites is a legitimate outcome — but
  they are counted and reported separately rather than averaged away.

A finding whose feature is absent from the matrix is recorded with
``status="feature_absent"`` instead of being dropped silently, mirroring
the skipped-site bookkeeping of :class:`loso_replication.loso.LosoResult`.

The module also carries :func:`simulate_findings_benchmark`, a synthetic
dataset whose columns ARE the registry features, with planted ground truth
(replicable / non-replicable / null findings) so the tabulation code path
that will consume the real fold outputs is validated end to end without
DUA data. Demo outputs are labeled synthetic and are not MDD findings.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from .findings import FINDINGS, Finding
from .loso import FoldResult

__all__ = [
    "FindingReplication",
    "FindingsBenchmarkDataset",
    "simulate_findings_benchmark",
    "tabulate_replication_rates",
]


@dataclass(frozen=True)
class FindingReplication:
    """Per-finding replication summary across LOSO folds.

    Attributes:
        key:
            Registry key of the finding.
        feature:
            Feature name in the harmonized matrix.
        modality:
            Feature modality (``"FC"``, ``"ALFF"`` or ``"ReHo"``).
        expected_direction:
            Registry direction of the case-control effect (``+1``/``-1``).
        citation:
            Short citation of the source publication.
        n_folds:
            Number of completed folds considered.
        n_train_significant:
            Folds where the finding's feature reached ``p < alpha`` on the
            training sites.
        n_direction_consistent:
            Train-significant folds whose held-out effect has the expected
            direction.
        n_replicated:
            Train-significant folds that are direction-consistent AND
            nominally significant at the held-out site.
        replication_rate:
            ``n_replicated / n_train_significant``; NaN when no fold is
            train-significant.
        mean_heldout_d:
            Mean held-out Cohen's d over completed folds (all folds, not
            only train-significant ones, so the effect-size summary cannot
            be inflated by conditioning on significance).
        status:
            ``"evaluated"`` or ``"feature_absent"`` (the finding's feature
            was not present in the matrix).
    """

    key: str
    feature: str
    modality: str
    expected_direction: int
    citation: str
    n_folds: int
    n_train_significant: int
    n_direction_consistent: int
    n_replicated: int
    replication_rate: float
    mean_heldout_d: float
    status: str


def tabulate_replication_rates(
    folds: list[FoldResult],
    feature_names: list[str],
    alpha: float,
    findings: tuple[Finding, ...] = FINDINGS,
) -> pd.DataFrame:
    """Tabulate per-finding replication rates over completed LOSO folds.

    Args:
        folds:
            Completed :class:`~loso_replication.loso.FoldResult` records,
            each carrying per-feature ``train_d``, ``train_p``, ``test_d``
            and ``test_p`` arrays aligned with ``feature_names``.
        feature_names:
            Column names of the (harmonized) feature matrix, aligned with
            the per-fold effect arrays.
        alpha:
            Nominal p-value threshold; must match the threshold the folds
            were run with.
        findings:
            The finding registry to score; defaults to the committed
            Paper 1 registry.

    Returns:
        pd.DataFrame: One row per finding, in registry order, with the
        counts and rates of :class:`FindingReplication`.

    Raises:
        ValueError: If any fold's effect arrays are not aligned with
            ``feature_names`` — a length mismatch means the table would
            silently attribute effects to the wrong finding.
    """
    names = list(feature_names)
    for f in folds:
        for arr_name in ("train_d", "train_p", "test_d", "test_p"):
            arr = getattr(f, arr_name, None)
            if arr is None:
                raise ValueError(
                    f"Fold {f.held_out_site} lacks {arr_name}; per-finding "
                    "tabulation needs per-feature train/test effect arrays."
                )
            if len(arr) != len(names):
                raise ValueError(
                    f"Fold {f.held_out_site}: {arr_name} has {len(arr)} entries "
                    f"but {len(names)} feature names were given; refusing to "
                    "tabulate a misaligned results set."
                )
    rows: list[dict] = []
    for finding in findings:
        if finding.feature not in names:
            rows.append(
                _row(finding, len(folds), 0, 0, 0, float("nan"), float("nan"),
                     "feature_absent")
            )
            continue
        j = names.index(finding.feature)
        n_train_sig = 0
        n_dir_consistent = 0
        n_replicated = 0
        heldout_ds: list[float] = []
        for f in folds:
            d_test = float(f.test_d[j])
            heldout_ds.append(d_test)
            if not float(f.train_p[j]) < alpha:
                continue
            n_train_sig += 1
            consistent = int(np.sign(d_test)) == finding.direction
            if consistent:
                n_dir_consistent += 1
                if float(f.test_p[j]) < alpha:
                    n_replicated += 1
        rate = (
            n_replicated / n_train_sig if n_train_sig > 0 else float("nan")
        )
        mean_d = float(np.mean(heldout_ds)) if heldout_ds else float("nan")
        rows.append(
            _row(finding, len(folds), n_train_sig, n_dir_consistent,
                 n_replicated, rate, mean_d, "evaluated")
        )
    return pd.DataFrame(rows)


def _row(
    finding: Finding,
    n_folds: int,
    n_train_sig: int,
    n_dir: int,
    n_rep: int,
    rate: float,
    mean_d: float,
    status: str,
) -> dict:
    """Build one output row for ``finding`` (helper for tabulation).

    Args:
        finding: The registry finding.
        n_folds: Number of completed folds.
        n_train_sig: Train-significant folds.
        n_dir: Direction-consistent folds.
        n_rep: Replicated folds.
        rate: Replication rate (NaN when undefined).
        mean_d: Mean held-out Cohen's d.
        status: ``"evaluated"`` or ``"feature_absent"``.

    Returns:
        dict: The row, keyed by the public column names.
    """
    return {
        "key": finding.key,
        "feature": finding.feature,
        "modality": finding.modality,
        "expected_direction": finding.direction,
        "citation": finding.citation,
        "n_folds": n_folds,
        "n_train_significant": n_train_sig,
        "n_direction_consistent": n_dir,
        "n_replicated": n_rep,
        "replication_rate": rate,
        "mean_heldout_d": mean_d,
        "status": status,
    }


@dataclass(frozen=True)
class FindingsBenchmarkDataset:
    """Synthetic findings-named dataset plus ground-truth bookkeeping.

    Attributes:
        X:
            (n_subjects, n_features) frame whose columns are the registry
            finding features plus extra null features.
        y:
            Binary labels, 1 = case, 0 = control.
        sites:
            Site label per subject.
        ground_truth:
            Mapping of finding key to its planted class:
            ``"replicable"`` (effect in the registry direction at every
            site), ``"non_replicable"`` (random sign per site) or
            ``"null"`` (no planted effect).
        null_features:
            Names of the additional pure-noise features.
    """

    X: pd.DataFrame
    y: np.ndarray
    sites: np.ndarray
    ground_truth: dict[str, str]
    null_features: list[str]


def simulate_findings_benchmark(
    n_sites: int = 6,
    n_per_site: int = 40,
    case_fraction: float = 0.5,
    n_extra_null: int = 12,
    effect_size: float = 0.8,
    batch_shift_scale: float = 0.6,
    batch_scale_scale: float = 0.15,
    seed: int = 0,
) -> FindingsBenchmarkDataset:
    """Simulate a multi-site dataset on the registry's own feature names.

    Ground truth is planted per finding and is fixed by design (not by
    seed): five findings are replicable in their registry direction
    (``yan2019_dmn_pcc_hypo``, ``yan2019_dmn_seed_hypo``,
    ``mulders2015_sgcc_dmn_hyper``, ``kaiser2015_dmn_hypo``,
    ``tozzi2020_dlpfc_hypo``), two are non-replicable with a random sign
    per site (``kaiser2015_salience_hypo``, ``li2013_reho_dmn_altered``),
    and one is null (``liu2013_alff_frontal_altered``). This exercises all
    three tabulation outcomes — replication, direction inconsistency, and
    absence of a detectable training effect — against known truth.

    Args:
        n_sites: Number of sites (batches) to simulate.
        n_per_site: Subjects per site.
        case_fraction: Probability that a subject is a case (label 1).
        n_extra_null: Additional pure-noise features (``null_XX``).
        effect_size: Cohen's d magnitude of planted effects.
        batch_shift_scale: SD of per-site additive batch offsets.
        batch_scale_scale: SD of per-site multiplicative batch scaling.
        seed: Seed for the random number generator; identical seeds
            reproduce identical datasets.

    Returns:
        FindingsBenchmarkDataset: The simulated data and ground truth.
    """
    rng = np.random.default_rng(seed)
    n = n_sites * n_per_site
    sites = np.repeat(np.arange(n_sites), n_per_site)
    y = (rng.random(n) < case_fraction).astype(int)

    replicable = (
        "yan2019_dmn_pcc_hypo",
        "yan2019_dmn_seed_hypo",
        "mulders2015_sgcc_dmn_hyper",
        "kaiser2015_dmn_hypo",
        "tozzi2020_dlpfc_hypo",
    )
    non_replicable = ("kaiser2015_salience_hypo", "li2013_reho_dmn_altered")
    null = ("liu2013_alff_frontal_altered",)
    ground_truth = {
        **{k: "replicable" for k in replicable},
        **{k: "non_replicable" for k in non_replicable},
        **{k: "null" for k in null},
    }

    feature_names = [f.feature for f in FINDINGS] + [
        f"null_{i:02d}" for i in range(n_extra_null)
    ]
    X = rng.normal(0.0, 1.0, size=(n, len(feature_names)))
    col = {name: i for i, name in enumerate(feature_names)}

    for finding in FINDINGS:
        j = col[finding.feature]
        cls = ground_truth[finding.key]
        if cls == "replicable":
            X[:, j] += (y - 0.5) * 2 * finding.direction * effect_size
        elif cls == "non_replicable":
            for s in range(n_sites):
                mask = sites == s
                sign = float(rng.choice([-1.0, 1.0]))
                X[mask, j] += (y[mask] - 0.5) * 2 * sign * effect_size
        # "null": no planted effect.

    # Planted site batch shifts (additive + multiplicative, label-independent),
    # so the demo exercises the harmonize-then-tabulate path, like the main
    # synthetic benchmark does.
    for s in range(n_sites):
        loc = rng.normal(0.0, batch_shift_scale, size=len(feature_names))
        scale = np.exp(rng.normal(0.0, batch_scale_scale, size=len(feature_names)))
        mask = sites == s
        X[mask] = X[mask] * scale + loc

    return FindingsBenchmarkDataset(
        X=pd.DataFrame(X, columns=feature_names),
        y=y,
        sites=np.array([f"site_{s}" for s in sites]),
        ground_truth=ground_truth,
        null_features=[f"null_{i:02d}" for i in range(n_extra_null)],
    )
