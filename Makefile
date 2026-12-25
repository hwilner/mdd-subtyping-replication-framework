# One-command entry points. Real-data runs require the REST-meta-MDD
# Phase II DUA and a local data root (never committed).

.PHONY: install test stage-demo benchmark-demo benchmark check-repro folds-demo paper1-demo diagnostics-demo qc-demo rates-demo

DATA_ROOT ?= data/demo

install:
	pip install -e ".[dev]"

test:
	python -m pytest -q

# Stage the synthetic demo dataset (no DUA needed).
stage-demo:
	python scripts/prepare_rest_meta_mdd.py --data-root $(DATA_ROOT) --synthetic

# Full demo: stage synthetic data, then run the LOSO benchmark.
benchmark-demo: stage-demo
	python scripts/run_loso.py --data-root $(DATA_ROOT)

# Real-data benchmark (post-DUA): make benchmark DATA_ROOT=/path/to/rest-meta-mdd
benchmark:
	python scripts/prepare_rest_meta_mdd.py --data-root $(DATA_ROOT)
	python scripts/run_loso.py --data-root $(DATA_ROOT)

# Fail if the committed reports/loso/ numbers no longer reproduce, so the
# figures quoted in docs/METHODS.md cannot go stale unnoticed.
check-repro:
	python scripts/check_demo_reproducibility.py

# Run every demo fold through the single-fold runner (issue #6), writing
# checksummed per-fold outputs under reports/loso/folds/.
folds-demo:
	python scripts/run_fold.py --data-root $(DATA_ROOT) --synthetic --all

# Regenerate the Paper 1 demo tables/figures from committed artifacts
# (issue #7 rendering infrastructure; reads reports/loso/ and
# reports/diagnostics/ only — never recomputes a benchmark quantity).
paper1-demo:
	python reports/paper1/make_tables.py
	python reports/paper1/make_figures.py

# Pre/post-harmonization batch-effect diagnostics on the staged demo
# dataset (issue #10 machinery; writes reports/diagnostics/).
diagnostics-demo:
	python scripts/run_diagnostics.py --data-root $(DATA_ROOT) --synthetic

# Motion and preprocessing input-QC report on a synthetic dataset with
# planted motion outliers (issue #13 machinery; writes reports/qc/).
qc-demo:
	python scripts/run_qc_report.py --data-root $(DATA_ROOT) --synthetic

# Per-finding replication-rate tabulation on the findings-named synthetic
# benchmark with planted ground truth (issue #14 machinery; writes
# reports/loso/replication_rates_demo.* and the Figure 4 demo SVG).
rates-demo:
	python scripts/run_replication_rates.py
