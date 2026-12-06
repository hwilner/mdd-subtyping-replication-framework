#!/usr/bin/env python
"""Tabulate per-finding LOSO replication rates — synthetic demo (issue #14 machinery).

Runs the exact code path that will tabulate the real-data fold outputs:
simulate a findings-named multi-site dataset with planted ground truth
(:func:`loso_replication.replication_rates.simulate_findings_benchmark`),
ComBat-harmonize it, run the leave-one-site-out benchmark, and tabulate
replication rates per published finding
(:func:`loso_replication.replication_rates.tabulate_replication_rates`).

Writes to ``reports/loso/``:

- ``replication_rates_demo.csv`` — machine-readable per-finding table;
- ``replication_rates_demo.md`` — the captioned paper-style table,
  including the planted ground-truth class per finding;
- ``fig4_replication_rates_demo.svg`` + ``fig4_replication_rates_demo_caption.md``
  — deterministic per-finding replication-rate figure (no plotting
  dependency; regenerates byte-identically).

Everything this script writes is a synthetic pipeline demonstration with
known planted truth — not an MDD finding. The real-data version is issue
#14 proper and stays blocked on the #2 -> #8 -> #9 chain; deliberately,
this script takes no ``--data-root`` argument so it cannot be pointed at
real data by mistake.

Usage:

    python scripts/run_replication_rates.py            # writes reports/loso/
    python scripts/run_replication_rates.py --out-dir /tmp/out
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from xml.sax.saxutils import escape

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from loso_replication.combat import combat  # noqa: E402
from loso_replication.loso import LosoReplicator  # noqa: E402
from loso_replication.replication_rates import (  # noqa: E402
    simulate_findings_benchmark,
    tabulate_replication_rates,
)

REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUT_DIR = REPO_ROOT / "reports" / "loso"

#: Every generated artifact carries this scope label.
SCOPE_LABEL = (
    "*Synthetic demonstration of the per-finding tabulation machinery with "
    "planted ground truth — not an MDD finding. The real-data version of "
    "this table is issue #14 and remains blocked on the #2 → #8 → #9 chain.*"
)

FIGURE_CAPTION = (
    "Figure 4 (synthetic demo). Per-finding leave-one-site-out replication "
    "rates for the eight registered MDD connectivity findings, from the "
    "findings-named synthetic benchmark with planted ground truth "
    "(replicable / non-replicable / null). A finding replicates in a fold "
    "when its feature is train-significant (p < 0.05) and the held-out "
    "effect is nominally significant in the registry direction; the rate is "
    "replicated folds over train-significant folds (em dash when no fold is "
    "train-significant). Source: reports/loso/replication_rates_demo.csv "
    "(deterministic synthetic benchmark; not an MDD finding). The real-data "
    "version of this figure is planned under issue #14 after real fold "
    "execution (issue #9)."
)

MODALITY_COLORS = {"FC": "#4c78a8", "ALFF": "#f58518", "ReHo": "#54a24b"}


def _fmt(x: float) -> str:
    """Format a metric value at three decimals.

    Args:
        x: The value to format.

    Returns:
        str: The formatted value, or an em dash for undefined entries.
    """
    return f"{x:.3f}" if pd.notna(x) else "—"


def render_rates_table_md(rates: pd.DataFrame, ground_truth: dict[str, str]) -> str:
    """Render the per-finding replication table as captioned markdown.

    Args:
        rates: The tabulated per-finding rates.
        ground_truth: Planted class per finding key (from the simulator).

    Returns:
        str: The markdown table.
    """
    lines = []
    for _, r in rates.iterrows():
        planted = ground_truth.get(r["key"], "—").replace("_", "-")
        lines.append(
            f"| {r['key']} | {r['modality']} | {r['expected_direction']:+d} "
            f"| {int(r['n_train_significant'])}/{int(r['n_folds'])} "
            f"| {int(r['n_direction_consistent'])} | {int(r['n_replicated'])} "
            f"| {_fmt(r['replication_rate'])} | {_fmt(r['mean_heldout_d'])} "
            f"| {planted} |"
        )
    body = "\n".join(lines)
    return (
        "**Table 4a. Per-finding synthetic LOSO replication rates "
        "(machinery demo).** A finding is *train-significant* in a fold when "
        "its feature reaches p < 0.05 on the training sites, "
        "*direction-consistent* when the held-out Cohen's d has the registry "
        "direction, and *replicated* when both hold and the held-out effect "
        "is nominally significant. The replication rate is replicated over "
        "train-significant folds; mean held-out d is over all folds so it "
        "cannot be inflated by conditioning on significance. Source: "
        f"`reports/loso/replication_rates_demo.csv`. {SCOPE_LABEL}\n\n"
        "| Finding key | Modality | Expected dir. | Train-sig. folds | "
        "Direction-consistent | Replicated | Replication rate | "
        "Mean held-out d | Planted class |\n"
        "|---|---|---:|---:|---:|---:|---:|---:|---|\n" + body + "\n"
    )


def render_rates_figure_svg(rates: pd.DataFrame) -> str:
    """Render per-finding replication rates as a deterministic bar-chart SVG.

    Args:
        rates: The tabulated per-finding rates.

    Returns:
        str: The SVG document (deterministic byte content).
    """
    width, height = 820, 470
    left, right, top, bottom = 64, 20, 72, 150
    plot_w = width - left - right
    plot_h = height - top - bottom
    n = len(rates)
    bar_w = plot_w / (n + 1)

    def y_pos(v: float) -> float:
        """Map a rate in [0, 1] to an SVG y coordinate.

        Args:
            v: The replication rate.

        Returns:
            float: The y pixel coordinate.
        """
        return top + plot_h * (1.0 - v)

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" '
        f'height="{height}" viewBox="0 0 {width} {height}" '
        'font-family="Helvetica, Arial, sans-serif">',
        "<title>Figure 4 (synthetic demo): per-finding LOSO replication "
        "rates</title>",
        f"<desc>{escape(FIGURE_CAPTION)}</desc>",
        f'<rect width="{width}" height="{height}" fill="white"/>',
    ]
    for i in range(6):
        v = i / 5.0
        y = y_pos(v)
        parts.append(
            f'<line x1="{left}" y1="{y:.2f}" x2="{width - right}" y2="{y:.2f}" '
            f'stroke="{"#888888" if i == 0 else "#dddddd"}" stroke-width="1"/>'
        )
        parts.append(
            f'<text x="{left - 8}" y="{y + 4:.2f}" text-anchor="end" '
            f'font-size="11" fill="#444444">{v:.1f}</text>'
        )
    for gi, (_, row) in enumerate(rates.iterrows()):
        v = row["replication_rate"]
        x = left + bar_w * (0.5 + gi)
        color = MODALITY_COLORS[row["modality"]]
        if pd.notna(v):
            if not (0.0 <= v <= 1.0):
                raise ValueError(
                    f"replication_rate={v} for {row['key']} is outside [0, 1]; "
                    "the tabulated artifact looks corrupt."
                )
            parts.append(
                f'<rect x="{x:.2f}" y="{y_pos(v):.2f}" width="{bar_w:.2f}" '
                f'height="{plot_h - (y_pos(v) - top):.2f}" fill="{color}"/>'
            )
            parts.append(
                f'<text x="{x + bar_w / 2:.2f}" y="{y_pos(v) - 5:.2f}" '
                f'text-anchor="middle" font-size="10" fill="#222222">'
                f"{v:.2f}</text>"
            )
        else:
            parts.append(
                f'<text x="{x + bar_w / 2:.2f}" y="{y_pos(0.0) - 5:.2f}" '
                f'text-anchor="middle" font-size="12" fill="#888888">—</text>'
            )
        # Rotated finding-key labels below the axis.
        lx = x + bar_w / 2
        ly = top + plot_h + 8
        parts.append(
            f'<text x="{lx:.2f}" y="{ly:.2f}" text-anchor="end" font-size="10" '
            f'fill="#222222" transform="rotate(-35 {lx:.2f} {ly:.2f})">'
            f"{row['key']}</text>"
        )
    parts.append(
        f'<text x="{left + plot_w / 2:.2f}" y="{height - 8}" '
        f'text-anchor="middle" font-size="13" fill="#222222">'
        f"Published finding (registry key)</text>"
    )
    parts.append(
        f'<text x="16" y="{top + plot_h / 2:.2f}" text-anchor="middle" '
        f'font-size="13" fill="#222222" transform="rotate(-90 16 '
        f'{top + plot_h / 2:.2f})">Replication rate</text>'
    )
    parts.append(
        f'<text x="{left + plot_w / 2:.2f}" y="24" text-anchor="middle" '
        f'font-size="14" font-weight="bold" fill="#111111">Figure 4 '
        f"(synthetic demo): per-finding LOSO replication rates</text>"
    )
    # Legend, top right, one row per modality present.
    modalities = [m for m in ("FC", "ALFF", "ReHo") if m in set(rates["modality"])]
    lx = width - right - 110
    ly = top - 28
    for bi, modality in enumerate(modalities):
        y = ly + bi * 18
        parts.append(
            f'<rect x="{lx}" y="{y - 10}" width="12" height="12" '
            f'fill="{MODALITY_COLORS[modality]}"/>'
        )
        parts.append(
            f'<text x="{lx + 18}" y="{y}" font-size="11" '
            f'fill="#222222">{modality}</text>'
        )
    parts.append("</svg>")
    return "\n".join(parts) + "\n"


def main(argv: list[str] | None = None) -> int:
    """Run the findings-demo tabulation and write the reports.

    Args:
        argv: Command-line arguments (defaults to ``sys.argv[1:]``).

    Returns:
        int: Exit code — 0 on success.
    """
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out-dir", type=Path, default=DEFAULT_OUT_DIR)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--alpha", type=float, default=0.05)
    args = ap.parse_args(argv)

    ds = simulate_findings_benchmark(seed=args.seed)
    X_h = combat(ds.X, ds.sites)
    result = LosoReplicator(alpha=args.alpha).run(X_h, ds.y, ds.sites)
    rates = tabulate_replication_rates(
        result.folds, list(X_h.columns), alpha=args.alpha
    )

    out = args.out_dir
    out.mkdir(parents=True, exist_ok=True)
    csv_path = out / "replication_rates_demo.csv"
    rates.to_csv(csv_path, index=False)
    (out / "replication_rates_demo.md").write_text(
        render_rates_table_md(rates, ds.ground_truth)
    )
    (out / "fig4_replication_rates_demo.svg").write_text(
        render_rates_figure_svg(rates)
    )
    (out / "fig4_replication_rates_demo_caption.md").write_text(
        f"**{FIGURE_CAPTION}**\n"
    )

    n_rep = int((rates["replication_rate"] >= 0.5).sum())
    print(f"Tabulated {len(rates)} findings over {len(result.folds)} folds; "
          f"{n_rep} replicate at rate >= 0.5 (synthetic ground truth: "
          f"5 replicable / 2 non-replicable / 1 null).")
    print(f"Wrote {csv_path} (+ captioned .md and Figure 4 SVG, all synthetic demo).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
