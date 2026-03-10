"""Reproduce the metrics and figures used in the Fitzpatrick17k blog post.

The script downloads the public annotation CSV if needed, filters to rows where
both consensus labels are known, computes agreement metrics, writes summary
tables, and regenerates the SVG figures used in the post.
"""

from __future__ import annotations

import json
import urllib.request
from pathlib import Path

import matplotlib

# Use a non-interactive backend so figure generation works in headless shells.
matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap
from sklearn.metrics import cohen_kappa_score


ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"
OUTPUT_DIR = ROOT / "outputs"
FIGURE_DIR = ROOT / "figures"
CSV_PATH = RAW_DIR / "fitzpatrick17k.csv"
CSV_URL = "https://raw.githubusercontent.com/mattgroh/fitzpatrick17k/master/fitzpatrick17k.csv"
LABELS = [1, 2, 3, 4, 5, 6]
ROMAN = ["I", "II", "III", "IV", "V", "VI"]
COARSE_ORDER = ["Light (I-II)", "Medium (III-IV)", "Dark (V-VI)"]


THEME = {
    "figure_bg": "#f4f4f4",
    "panel_bg": "#f4f4f4",
    "text": "#050505",
    "secondary": "#333333",
    "border": "#050505",
    "grid": "#e6e6e6",
    "bar_primary": "#222222",
    "bar_secondary": "#9a9a9a",
    "heat_low": "#e4e4e4",
    "heat_high": "#222222",
}


def ensure_directories() -> None:
    """Create the output directories expected by the analysis pipeline."""
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    FIGURE_DIR.mkdir(parents=True, exist_ok=True)


def ensure_csv() -> Path:
    """Return the local CSV path, downloading the public file on first run."""
    ensure_directories()
    if not CSV_PATH.exists():
        print(f"Downloading {CSV_URL} -> {CSV_PATH}")
        urllib.request.urlretrieve(CSV_URL, CSV_PATH)
    return CSV_PATH


def load_comparable_rows() -> tuple[pd.DataFrame, pd.DataFrame]:
    """Load the full CSV and the subset where both consensus labels are known."""
    csv_path = ensure_csv()
    full_df = pd.read_csv(csv_path)
    filtered = full_df.loc[
        # `-1` is the dataset's unknown-label sentinel.
        (full_df["fitzpatrick_scale"] != -1)
        & (full_df["fitzpatrick_centaur"] != -1),
        ["fitzpatrick_scale", "fitzpatrick_centaur"],
    ].copy()
    filtered["fitzpatrick_scale"] = filtered["fitzpatrick_scale"].astype(int)
    filtered["fitzpatrick_centaur"] = filtered["fitzpatrick_centaur"].astype(int)
    return full_df, filtered


def bucket_for_label(value: int) -> str:
    """Collapse a Fitzpatrick type into the coarse buckets used in the post."""
    if value <= 2:
        return "Light (I-II)"
    if value <= 4:
        return "Medium (III-IV)"
    return "Dark (V-VI)"


def build_confusion(filtered: pd.DataFrame) -> pd.DataFrame:
    """Build a dense 6x6 confusion matrix for the two consensus pipelines."""
    matrix = pd.crosstab(
        filtered["fitzpatrick_scale"],
        filtered["fitzpatrick_centaur"],
    )
    return matrix.reindex(index=LABELS, columns=LABELS, fill_value=0)


def summarize(full_df: pd.DataFrame, filtered: pd.DataFrame, matrix: pd.DataFrame) -> dict[str, float | int]:
    """Compute the summary metrics cited in the post and README."""
    values = matrix.to_numpy(dtype=float)
    total = int(values.sum())
    exact = float(np.trace(values))
    row_idx = np.arange(values.shape[0])
    col_idx = np.arange(values.shape[1])
    # This gives a 6x6 grid of step distances so near-miss agreement can be
    # counted without looping cell by cell.
    distance = np.abs(np.subtract.outer(row_idx, col_idx))
    within_one = float(values[distance <= 1].sum())
    within_two = float(values[distance <= 2].sum())

    scale_bucket = filtered["fitzpatrick_scale"].map(bucket_for_label)
    centaur_bucket = filtered["fitzpatrick_centaur"].map(bucket_for_label)
    same_bucket = int((scale_bucket == centaur_bucket).sum())
    different_bucket = int(total - same_bucket)

    summary: dict[str, float | int] = {
        "total_rows": int(len(full_df)),
        "known_rows": total,
        "exact_match_count": int(exact),
        "exact_match_pct": exact / total * 100.0,
        "within_one_count": int(within_one),
        "within_one_pct": within_one / total * 100.0,
        "within_two_count": int(within_two),
        "within_two_pct": within_two / total * 100.0,
        "unweighted_kappa": float(
            cohen_kappa_score(
                filtered["fitzpatrick_scale"],
                filtered["fitzpatrick_centaur"],
                labels=LABELS,
            )
        ),
        "quadratic_weighted_kappa": float(
            cohen_kappa_score(
                filtered["fitzpatrick_scale"],
                filtered["fitzpatrick_centaur"],
                labels=LABELS,
                weights="quadratic",
            )
        ),
        "same_bucket_count": same_bucket,
        "same_bucket_pct": same_bucket / total * 100.0,
        "different_bucket_count": different_bucket,
        "different_bucket_pct": different_bucket / total * 100.0,
    }
    return summary


def write_outputs(filtered: pd.DataFrame, matrix: pd.DataFrame, summary: dict[str, float | int]) -> None:
    """Write the machine-readable tables and text summaries used by the repo."""
    scale_bucket = filtered["fitzpatrick_scale"].map(bucket_for_label)
    centaur_bucket = filtered["fitzpatrick_centaur"].map(bucket_for_label)

    bucket_distribution = pd.DataFrame(
        {
            "bucket": COARSE_ORDER,
            "scale_ai_count": [
                int((scale_bucket == bucket).sum()) for bucket in COARSE_ORDER
            ],
            "centaur_count": [
                int((centaur_bucket == bucket).sum()) for bucket in COARSE_ORDER
            ],
        }
    )
    bucket_distribution["scale_ai_pct"] = (
        bucket_distribution["scale_ai_count"] / len(filtered) * 100.0
    )
    bucket_distribution["centaur_pct"] = (
        bucket_distribution["centaur_count"] / len(filtered) * 100.0
    )

    bucket_switches = (
        pd.crosstab(scale_bucket, centaur_bucket)
        .reindex(index=COARSE_ORDER, columns=COARSE_ORDER, fill_value=0)
        .rename_axis(index="scale_ai_bucket", columns="centaur_bucket")
    )

    (OUTPUT_DIR / "summary.json").write_text(
        json.dumps(summary, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )

    summary_lines = [
        f"total_rows={summary['total_rows']}",
        f"known_rows={summary['known_rows']}",
        f"exact_match_count={summary['exact_match_count']}",
        f"exact_match_pct={summary['exact_match_pct']:.2f}",
        f"within_one_count={summary['within_one_count']}",
        f"within_one_pct={summary['within_one_pct']:.2f}",
        f"within_two_count={summary['within_two_count']}",
        f"within_two_pct={summary['within_two_pct']:.2f}",
        f"unweighted_kappa={summary['unweighted_kappa']:.3f}",
        f"quadratic_weighted_kappa={summary['quadratic_weighted_kappa']:.3f}",
        f"same_bucket_count={summary['same_bucket_count']}",
        f"same_bucket_pct={summary['same_bucket_pct']:.2f}",
        f"different_bucket_count={summary['different_bucket_count']}",
        f"different_bucket_pct={summary['different_bucket_pct']:.2f}",
    ]
    (OUTPUT_DIR / "summary.txt").write_text("\n".join(summary_lines) + "\n", encoding="utf-8")
    matrix.to_csv(OUTPUT_DIR / "confusion_matrix.csv", index_label="scale_ai_label")
    bucket_distribution.to_csv(OUTPUT_DIR / "bucket_distribution.csv", index=False)
    bucket_switches.to_csv(OUTPUT_DIR / "bucket_switches.csv")


def setup_fonts() -> None:
    """Keep figure typography consistent across generated SVGs."""
    plt.rcParams.update(
        {
            "font.family": "DejaVu Sans",
            "axes.titlesize": 16,
            "axes.labelsize": 11,
            "xtick.labelsize": 10,
            "ytick.labelsize": 10,
            "svg.fonttype": "path",
        }
    )


def style_axes(ax: plt.Axes, y_grid: bool = True) -> None:
    """Apply the shared monochrome styling used across figures."""
    ax.set_facecolor(THEME["panel_bg"])
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color(THEME["border"])
    ax.spines["bottom"].set_color(THEME["border"])
    ax.tick_params(colors=THEME["text"])
    ax.xaxis.label.set_color(THEME["text"])
    ax.yaxis.label.set_color(THEME["text"])
    ax.title.set_color(THEME["text"])
    if y_grid:
        ax.grid(axis="y", color=THEME["grid"], linewidth=0.8)
        ax.set_axisbelow(True)


def save_figure(fig: plt.Figure, filename: str) -> None:
    """Save a figure into the repo's `figures/` directory and close it."""
    fig.savefig(FIGURE_DIR / filename, format="svg", bbox_inches="tight", facecolor=fig.get_facecolor())
    plt.close(fig)


def make_agreement_metrics(matrix: pd.DataFrame) -> None:
    """Render the exact / within-one / within-two agreement bar chart."""
    values = matrix.to_numpy(dtype=float)
    total = values.sum()
    distance = np.abs(np.subtract.outer(np.arange(6), np.arange(6)))
    metrics = np.array(
        [
            np.trace(values),
            values[distance <= 1].sum(),
            values[distance <= 2].sum(),
        ]
    ) / total * 100.0
    labels = ["Exact match", "Within 1 type", "Within 2 types"]

    fig, ax = plt.subplots(figsize=(8.6, 4.8), dpi=160)
    fig.patch.set_facecolor(THEME["figure_bg"])
    bars = ax.bar(
        labels,
        metrics,
        color=[THEME["bar_primary"], THEME["bar_secondary"], THEME["bar_secondary"]],
        width=0.62,
    )
    ax.set_ylim(0, 110)
    ax.set_ylabel("Percent of images")
    ax.set_title("Agreement looks different depending on the rule", pad=14)
    style_axes(ax)

    for bar, value in zip(bars, metrics):
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            value + 1.2,
            f"{value:.1f}%",
            ha="center",
            va="bottom",
            color=THEME["text"],
            fontsize=11,
        )

    fig.tight_layout()
    save_figure(fig, "agreement-metrics.svg")


def make_confusion_matrix(matrix: pd.DataFrame) -> None:
    """Render the 6x6 confusion matrix comparing the two consensus columns."""
    values = matrix.to_numpy(dtype=float)
    cmap = LinearSegmentedColormap.from_list("mono_heat", [THEME["heat_low"], THEME["heat_high"]])

    fig, ax = plt.subplots(figsize=(8.3, 7.4), dpi=160)
    fig.patch.set_facecolor(THEME["figure_bg"])
    ax.set_facecolor(THEME["panel_bg"])
    ax.imshow(values, cmap=cmap, aspect="equal")
    ax.set_xticks(np.arange(6), ROMAN)
    ax.set_yticks(np.arange(6), ROMAN)
    ax.set_xlabel("Centaur Labs consensus type")
    ax.set_ylabel("Scale AI consensus type")
    ax.set_title("Most disagreements stay close to the diagonal", pad=10)
    ax.tick_params(colors=THEME["text"])
    ax.xaxis.label.set_color(THEME["text"])
    ax.yaxis.label.set_color(THEME["text"])
    ax.title.set_color(THEME["text"])

    ax.set_xticks(np.arange(-0.5, 6, 1), minor=True)
    ax.set_yticks(np.arange(-0.5, 6, 1), minor=True)
    ax.grid(which="minor", color=THEME["grid"], linewidth=0.8)
    ax.tick_params(which="minor", bottom=False, left=False)
    for spine in ax.spines.values():
        spine.set_visible(False)

    threshold = values.max() * 0.45
    for row in range(values.shape[0]):
        for col in range(values.shape[1]):
            color = THEME["figure_bg"] if values[row, col] > threshold else THEME["text"]
            ax.text(col, row, f"{int(values[row, col])}", ha="center", va="center", color=color, fontsize=10)

    fig.tight_layout()
    save_figure(fig, "consensus-confusion-matrix.svg")


def make_bucket_consistency(summary: dict[str, float | int]) -> None:
    """Render the coarse-bucket stability chart used in the post."""
    values = np.array(
        [summary["same_bucket_pct"], summary["different_bucket_pct"]],
        dtype=float,
    )
    labels = ["Same fairness bucket", "Different fairness bucket"]

    fig, ax = plt.subplots(figsize=(8.6, 4.8), dpi=160)
    fig.patch.set_facecolor(THEME["figure_bg"])
    bars = ax.bar(labels, values, color=[THEME["bar_primary"], THEME["bar_secondary"]], width=0.58)
    ax.set_ylim(0, 100)
    ax.set_ylabel("Percent of comparable images")
    ax.set_title("Bucket changes are common enough to matter", pad=10)
    style_axes(ax)

    for bar, value in zip(bars, values):
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            value + 1.8,
            f"{value:.1f}%",
            ha="center",
            va="bottom",
            color=THEME["text"],
            fontsize=11,
        )

    fig.tight_layout()
    save_figure(fig, "bucket-consistency.svg")


def make_representation_shift(filtered: pd.DataFrame) -> None:
    """Render the pipeline-level shift in light / medium / dark composition."""
    scale_bucket = filtered["fitzpatrick_scale"].map(bucket_for_label)
    centaur_bucket = filtered["fitzpatrick_centaur"].map(bucket_for_label)
    total = len(filtered)
    scale_pct = np.array([(scale_bucket == bucket).sum() for bucket in COARSE_ORDER], dtype=float) / total * 100.0
    centaur_pct = np.array([(centaur_bucket == bucket).sum() for bucket in COARSE_ORDER], dtype=float) / total * 100.0

    x = np.arange(3)
    width = 0.34

    fig, ax = plt.subplots(figsize=(8.8, 5.0), dpi=160)
    fig.patch.set_facecolor(THEME["figure_bg"])
    ax.bar(x - width / 2, scale_pct, width, label="Scale AI consensus", color=THEME["bar_primary"])
    ax.bar(x + width / 2, centaur_pct, width, label="Centaur Labs consensus", color=THEME["bar_secondary"])
    ax.set_xticks(x, COARSE_ORDER)
    ax.set_ylabel("Percent of labeled images")
    ax.set_ylim(0, max(scale_pct.max(), centaur_pct.max()) + 8)
    ax.set_title("Pipeline choice shifts the subgroup mix", pad=10)
    style_axes(ax)

    legend = ax.legend(frameon=False, loc="upper right")
    for text in legend.get_texts():
        text.set_color(THEME["text"])

    fig.tight_layout()
    save_figure(fig, "representation-shift.svg")


def main() -> None:
    """Run the full analysis pipeline from raw CSV to saved outputs."""
    setup_fonts()
    full_df, filtered = load_comparable_rows()
    matrix = build_confusion(filtered)
    summary = summarize(full_df, filtered, matrix)
    write_outputs(filtered, matrix, summary)
    make_agreement_metrics(matrix)
    make_confusion_matrix(matrix)
    make_bucket_consistency(summary)
    make_representation_shift(filtered)
    print(json.dumps(summary, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
