# Usage guide

This guide is the release-facing companion to the README. It records how to
install, exercise, validate, and cite the framework without confusing the
committed synthetic demonstration with the DUA-gated REST-meta-MDD Phase II
analysis.

## Current status

- The package version is `0.1.0` (`pyproject.toml` and `CITATION.cff`).
- The committed benchmark, diagnostics, QC, replication-rate, and Paper 1
  rendering outputs are a **synthetic demonstration — not an MDD finding**.
- No real REST-meta-MDD Phase II result exists in this repository yet. Real
  analysis remains blocked on the DUA task (#2) and then the harmonization,
  fold-execution, and results chain (#8 → #9 → #14).
- A tagged code release remains deferred until the scientific owner approves
  the real-data results package and the clean-environment release re-run
  tracked by #11.

## Install

```bash
git clone https://github.com/hwilner/mdd-subtyping-replication-framework.git
cd mdd-subtyping-replication-framework
pip install -e ".[dev]"
```

`neuroCombat` is optional. Install `.[neurocombat]` to cross-check the
built-in empirical-Bayes ComBat implementation against the optional backend.

## Validate the checkout

```bash
python -m pytest -q
python -m compileall -q src scripts reports/paper1 tests
make check-repro
```

`make check-repro` recomputes the committed demo LOSO summary and fails if
any of the eight pinned summary keys drifts. A green test suite validates
code behavior only; it is not evidence for a biological claim.

## Run the synthetic demo path

The demo path requires no DUA and writes only synthetic outputs:

```bash
make benchmark-demo     # stage the FC demo dataset and run LOSO
make folds-demo         # write checksummed per-fold records
make diagnostics-demo   # pre/post-ComBat batch diagnostics demo
make qc-demo            # motion/input-QC demo with planted outliers
make rates-demo         # per-finding replication-rate demo
make paper1-demo        # regenerate demo Tables 1-3 and Figures 2-3
```

The regeneration targets are deterministic. If any committed output is
stale, the corresponding freshness guard in `tests/` fails.

## Real-data path after DUA approval

After the scientific owner documents REST-meta-MDD Phase II access in
[docs/DATA_ACCESS.md](DATA_ACCESS.md), stage a local data root with
`phenotypes.csv` plus the feature matrix for each modality being analyzed.
Real subject-level data must remain outside the repository. Then run:

```bash
make benchmark DATA_ROOT=/path/to/rest-meta-mdd
python scripts/run_qc_report.py --data-root /path/to/rest-meta-mdd --modality FC
python scripts/run_diagnostics.py --data-root /path/to/rest-meta-mdd --modality FC
python scripts/run_fold.py --data-root /path/to/rest-meta-mdd --all
```

Repeat the QC and diagnostics commands for `ALFF` and `ReHo` when those
modalities are staged. Derived real-data reports may be committed only when they comply with the approved DUA terms and contain no subject-level data.

## Library example

```python
from loso_replication import LosoReplicator, combat, simulate_multisite

ds = simulate_multisite(seed=0)
harmonized = combat(ds.X, ds.sites)
result = LosoReplicator().run(harmonized, ds.y, ds.sites)
print(result.summary())
```

For config-driven, checksummed execution, use `benchmark.run_fold` and the
fold-record schema documented in [docs/PAPER2_HANDOFF.md](PAPER2_HANDOFF.md)
and [src/loso_replication/README.md](../src/loso_replication/README.md).

## Artifact map

| Path | Contents | Current scope |
|---|---|---|
| `reports/loso/` | LOSO summary, fold metrics, fold records, replication-rate demo | Synthetic demonstration |
| `reports/diagnostics/` | Pre/post-ComBat diagnostics JSON and Markdown | Synthetic demonstration |
| `reports/qc/` | Motion/input-QC JSON, Markdown, and SVG | Synthetic demonstration |
| `reports/paper1/` | Paper 1 tables and demo figure renderers/outputs | Synthetic rendering contract |
| `docs/RESULTS.md` | Paper-style measured record and validation log | Synthetic results plus real-data shells |
| `CITATION.cff` | Citation metadata for the software release | Release metadata |
| `LICENSE` | MIT license text | Legal terms |

## Citation and license

Cite the software using [CITATION.cff](../CITATION.cff). The code is released
under the MIT [LICENSE](../LICENSE). Do not cite the synthetic demo numbers
as MDD findings; cite them only as validation of the framework machinery.

## Release checklist status

The following #11 release gates are complete on the demo track: usage docs,
license file, citation file, deterministic regeneration commands, and a
clean-environment validation record in [docs/RESULTS.md](RESULTS.md).
The remaining gates are the post-DUA headline-result reproduction, final
scientific-owner approval, and the tagged release itself.
