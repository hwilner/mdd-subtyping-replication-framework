#!/usr/bin/env python
"""Render Paper 1 figures from committed artifacts (issue #7).

Reads only committed results artifacts and writes SVG figures — no
benchmark quantity is recomputed, and no plotting dependency is required
(the SVG is emitted directly so the figure regenerates byte-identically in
any environment, CI included).

Currently rendered:

- Figure 2 (synthetic demo): the three LOSO replication metrics for each
  held-out site, from ``reports/loso/loso_fold_metrics.csv``. The real-data
  version of this figure is authorized by issue #14 after fold execution
  (issue #9); this demo rendering exists to lock the plotting contract.

- Figure 3 (synthetic demo): pre- versus post-ComBat site-effect
  diagnostics, from ``reports/diagnostics/batch_effect_diagnostics_FC.json``.
  The real-data version of this figure is authorized by issue #10 after
  harmonization (issue #8) and QC (issue #13); this demo rendering exists
  to lock the plotting contract. Reports not labeled synthetic are refused
  so a real-data diagnostics JSON can never be rendered as a "demo"
  figure.

Usage:

    python reports/paper1/make_figures.py            # writes reports/paper1/
    python reports/paper1/make_figures.py --out-dir /tmp/out
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_LOSO_DIR = REPO_ROOT / "reports" / "loso"
DEFAULT_DIAGNOSTICS_DIR = REPO_ROOT / "reports" / "diagnostics"
DEFAULT_OUT_DIR = REPO_ROOT / "reports" / "paper1"

METRICS = (
    ("sign_consistency", "Sign consistency", "#4c78a8"),
    ("effect_map_correlation", "Effect-map correlation", "#f58518"),
    ("heldout_significance", "Held-out significance", "#54a24b"),
)

CAPTION = (
    "Figure 2 (synthetic demo). Leave-one-site-out replication metrics by "
    "held-out site: sign consistency, effect-map correlation, and held-out "
    "significance for the six synthetic demo sites. Source: "
    "reports/loso/loso_fold_metrics.csv (deterministic synthetic benchmark; "
    "not an MDD finding). The real-data version of this figure is planned "
    "under issue #14 after real fold execution (issue #9)."
)


def render_figure2(folds: pd.DataFrame) -> str:
    """Render the per-site metric distribution as a grouped-bar SVG.

    Args:
        folds: The committed per-fold metrics.

    Returns:
        str: The SVG document (deterministic byte content).

    Raises:
        ValueError: If a metric value falls outside [0, 1] — these are
            fractions/correlations of a replication benchmark, and an
            out-of-range value means the artifact is corrupt.
    """
    width, height = 780, 440
    left, right, top, bottom = 64, 20, 56, 76
    plot_w = width - left - right
    plot_h = height - top - bottom
    sites = [str(s) for s in folds["held_out_site"]]
    n_groups = len(sites)
    n_bars = len(METRICS)
    group_w = plot_w / n_groups
    bar_w = group_w / (n_bars + 1)

    def y_pos(v: float) -> float:
        """Map a metric value in [0, 1] to an SVG y coordinate.

        Args:
            v: The metric value.

        Returns:
            float: The y pixel coordinate.
        """
        return top + plot_h * (1.0 - v)

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" '
        f'height="{height}" viewBox="0 0 {width} {height}" '
        'font-family="Helvetica, Arial, sans-serif">',
        f"<title>Figure 2 (synthetic demo): LOSO replication metrics by "
        f"held-out site</title>",
        f"<desc>{CAPTION}</desc>",
        f'<rect width="{width}" height="{height}" fill="white"/>',
    ]
    # Gridlines and y-axis labels at 0.0, 0.2, ..., 1.0.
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
    # Bars.
    for gi, (_, row) in enumerate(folds.iterrows()):
        gx = left + gi * group_w
        for bi, (col, _label, color) in enumerate(METRICS):
            v = float(row[col])
            if not (0.0 <= v <= 1.0):
                raise ValueError(
                    f"{col}={v} for {row['held_out_site']} is outside [0, 1]; "
                    "the committed artifact looks corrupt."
                )
            x = gx + bar_w * (0.5 + bi)
            parts.append(
                f'<rect x="{x:.2f}" y="{y_pos(v):.2f}" width="{bar_w:.2f}" '
                f'height="{plot_h - (y_pos(v) - top):.2f}" fill="{color}"/>'
            )
        parts.append(
            f'<text x="{gx + group_w / 2:.2f}" y="{height - bottom + 18}" '
            f'text-anchor="middle" font-size="12" fill="#222222">'
            f'{row["held_out_site"]}</text>'
        )
    # Axis titles.
    parts.append(
        f'<text x="{left + plot_w / 2:.2f}" y="{height - 14}" '
        f'text-anchor="middle" font-size="13" fill="#222222">'
        f'Held-out site</text>'
    )
    parts.append(
        f'<text x="16" y="{top + plot_h / 2:.2f}" text-anchor="middle" '
        f'font-size="13" fill="#222222" transform="rotate(-90 16 '
        f'{top + plot_h / 2:.2f})">Metric value</text>'
    )
    parts.append(
        f'<text x="{left + plot_w / 2:.2f}" y="24" text-anchor="middle" '
        f'font-size="14" font-weight="bold" fill="#111111">Figure 2 '
        f'(synthetic demo): LOSO replication metrics by held-out site</text>'
    )
    # Legend, top right, one row per metric.
    lx = width - right - 190
    ly = top - 16
    for bi, (_col, label, color) in enumerate(METRICS):
        y = ly + bi * 18
        parts.append(
            f'<rect x="{lx}" y="{y - 10}" width="12" height="12" '
            f'fill="{color}"/>'
        )
        parts.append(
            f'<text x="{lx + 18}" y="{y}" font-size="11" '
            f'fill="#222222">{label}</text>'
        )
    parts.append("</svg>")
    return "\n".join(parts) + "\n"


def render_figure3(diag: dict) -> tuple[str, str]:
    """Render pre/post-ComBat diagnostics as a grouped-bar SVG.

    Args:
        diag: The committed diagnostics report (parsed JSON) with ``pre``,
            ``post``, and ``biological_preservation`` blocks.

    Returns:
        tuple[str, str]: The SVG document (deterministic byte content) and
        the caption text.

    Raises:
        ValueError: If the report is not labeled synthetic, is missing a
            required block, or a plotted value falls outside [0, 1] — a
            corrupt or real-data artifact must never be rendered as the
            demo figure.
    """
    if diag.get("synthetic") is not True:
        raise ValueError(
            "Figure 3 is the synthetic-demo rendering; refusing a "
            "diagnostics report whose 'synthetic' flag is not true."
        )
    try:
        pre, post = diag["pre"], diag["post"]
        preservation = diag["biological_preservation"]
        chance = float(pre["site_classification"]["chance_majority"])
        groups = (
            ("Site variance (eta^2, mean)",
             float(pre["eta_squared_mean"]), float(post["eta_squared_mean"])),
            ("Site-classification accuracy",
             float(pre["site_classification"]["accuracy"]),
             float(post["site_classification"]["accuracy"])),
            ("Site-mean spread (mean)",
             float(pre["site_mean_spread"]["mean"]),
             float(post["site_mean_spread"]["mean"])),
        )
        corr = float(preservation["effect_map_correlation"])
    except (KeyError, TypeError) as exc:
        raise ValueError(
            f"Diagnostics report is missing a required block: {exc!r}"
        ) from exc
    for label, pre_v, post_v in groups:
        for name, v in (("pre", pre_v), ("post", post_v)):
            if not (0.0 <= v <= 1.0):
                raise ValueError(
                    f"{label} ({name})={v} is outside [0, 1]; the "
                    "committed artifact looks corrupt."
                )
    if not (0.0 <= chance <= 1.0 and -1.0 <= corr <= 1.0):
        raise ValueError(
            f"chance={chance}, effect-map correlation={corr} outside range; "
            "the committed artifact looks corrupt."
        )

    caption = (
        "Figure 3 (synthetic demo). Pre- versus post-ComBat site-effect "
        "diagnostics on the staged synthetic demo dataset: per-feature "
        "site variance (eta^2, mean), cross-validated site-classification "
        "accuracy (dashed line: majority-class chance), and between-site "
        "mean spread, before and after harmonization; the case-control "
        f"effect map is preserved (pre/post correlation {corr:.3f}). "
        "Source: reports/diagnostics/batch_effect_diagnostics_FC.json "
        "(deterministic synthetic diagnostics; not an MDD finding). The "
        "real-data version of this figure is planned under issue #10 "
        "after harmonization (issue #8) and QC (issue #13)."
    )

    width, height = 780, 440
    left, right, top, bottom = 64, 20, 56, 76
    plot_w = width - left - right
    plot_h = height - top - bottom
    n_groups = len(groups)
    group_w = plot_w / n_groups
    bar_w = group_w / 3

    def y_pos(v: float) -> float:
        """Map a value in [0, 1] to an SVG y coordinate.

        Args:
            v: The diagnostic value.

        Returns:
            float: The y pixel coordinate.
        """
        return top + plot_h * (1.0 - v)

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" '
        f'height="{height}" viewBox="0 0 {width} {height}" '
        'font-family="Helvetica, Arial, sans-serif">',
        "<title>Figure 3 (synthetic demo): pre- vs post-ComBat site-effect "
        "diagnostics</title>",
        f"<desc>{caption}</desc>",
        f'<rect width="{width}" height="{height}" fill="white"/>',
    ]
    # Gridlines and y-axis labels at 0.0, 0.2, ..., 1.0.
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
    # Dashed chance-accuracy reference line.
    parts.append(
        f'<line x1="{left}" y1="{y_pos(chance):.2f}" x2="{width - right}" '
        f'y2="{y_pos(chance):.2f}" stroke="#b279a2" stroke-width="1.5" '
        'stroke-dasharray="6,4"/>'
    )

    # Bars with value labels.
    for gi, (label, pre_v, post_v) in enumerate(groups):
        gx = left + gi * group_w
        for bi, (v, color) in enumerate(
            ((pre_v, "#4c78a8"), (post_v, "#f58518"))
        ):
            x = gx + bar_w * (0.5 + bi)
            parts.append(
                f'<rect x="{x:.2f}" y="{y_pos(v):.2f}" width="{bar_w:.2f}" '
                f'height="{plot_h - (y_pos(v) - top):.2f}" fill="{color}"/>'
            )
            parts.append(
                f'<text x="{x + bar_w / 2:.2f}" y="{y_pos(v) - 5:.2f}" '
                f'text-anchor="middle" font-size="10" fill="#222222">'
                f'{v:.3f}</text>'
            )
        parts.append(
            f'<text x="{gx + group_w / 2:.2f}" y="{height - bottom + 18}" '
            f'text-anchor="middle" font-size="12" fill="#222222">'
            f'{label}</text>'
        )
    # Axis titles.
    parts.append(
        f'<text x="{left + plot_w / 2:.2f}" y="{height - 14}" '
        f'text-anchor="middle" font-size="13" fill="#222222">'
        f'Diagnostic</text>'
    )
    parts.append(
        f'<text x="16" y="{top + plot_h / 2:.2f}" text-anchor="middle" '
        f'font-size="13" fill="#222222" transform="rotate(-90 16 '
        f'{top + plot_h / 2:.2f})">Value</text>'
    )
    parts.append(
        f'<text x="{left + plot_w / 2:.2f}" y="20" text-anchor="middle" '
        f'font-size="14" font-weight="bold" fill="#111111">Figure 3 '
        f'(synthetic demo): pre- vs post-ComBat site-effect '
        f'diagnostics</text>'
    )
    # Biological-signal preservation annotation, under the title.
    parts.append(
        f'<text x="{left + plot_w / 2:.2f}" y="38" text-anchor="middle" '
        f'font-size="12" fill="#222222">effect-map correlation '
        f'(pre vs post) = {corr:.3f}</text>'
    )
    # Legend, top left inside the plot: the two harmonization states plus
    # the dashed chance-accuracy reference.
    lx = left + 12
    ly = top + 4
    for bi, (blabel, color) in enumerate(
        (("pre-ComBat", "#4c78a8"), ("post-ComBat", "#f58518"))
    ):
        y = ly + bi * 18
        parts.append(
            f'<rect x="{lx}" y="{y - 10}" width="12" height="12" '
            f'fill="{color}"/>'
        )
        parts.append(
            f'<text x="{lx + 18}" y="{y}" font-size="11" '
            f'fill="#222222">{blabel}</text>'
        )
    y = ly + 2 * 18
    parts.append(
        f'<line x1="{lx}" y1="{y - 4}" x2="{lx + 12}" y2="{y - 4}" '
        'stroke="#b279a2" stroke-width="1.5" stroke-dasharray="4,3"/>'
    )
    parts.append(
        f'<text x="{lx + 18}" y="{y}" font-size="11" fill="#222222">'
        f'chance (majority) = {chance:.3f}</text>'
    )
    parts.append("</svg>")
    return "\n".join(parts) + "\n", caption


def main(argv: list[str] | None = None) -> int:
    """Render all Paper 1 figures from the committed artifacts.

    Args:
        argv: Command-line arguments (defaults to ``sys.argv[1:]``).

    Returns:
        int: Exit code — 0 on success.
    """
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--loso-dir", type=Path, default=DEFAULT_LOSO_DIR)
    ap.add_argument(
        "--diagnostics-dir", type=Path, default=DEFAULT_DIAGNOSTICS_DIR
    )
    ap.add_argument("--out-dir", type=Path, default=DEFAULT_OUT_DIR)
    args = ap.parse_args(argv)

    folds = pd.read_csv(args.loso_dir / "loso_fold_metrics.csv")
    diag = json.loads(
        (args.diagnostics_dir / "batch_effect_diagnostics_FC.json").read_text()
    )
    args.out_dir.mkdir(parents=True, exist_ok=True)
    out = args.out_dir / "fig2_loso_metrics_by_site_demo.svg"
    out.write_text(render_figure2(folds))
    (args.out_dir / "fig2_caption.md").write_text(f"**{CAPTION}**\n")
    print(f"wrote {out}")
    svg3, caption3 = render_figure3(diag)
    out3 = args.out_dir / "fig3_pre_post_combat_diagnostics_demo.svg"
    out3.write_text(svg3)
    (args.out_dir / "fig3_caption.md").write_text(f"**{caption3}**\n")
    print(f"wrote {out3}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
