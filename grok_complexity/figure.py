"""Render descriptive subgroup charts after running analyze.py."""

import csv
import math
from pathlib import Path
from statistics import mean

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter, PercentFormatter

ROOT = Path(__file__).resolve().parent
LEVELS = [4, 8, 12]
colors = {"P": "#34445B", "F26": "#BB4D19", "F34": "#066D85"}


def draw(folder=ROOT):
    levels = list(csv.DictReader((folder / "levels.csv").open()))
    metrics = list(csv.DictReader((folder / "metrics.csv").open()))
    incomplete = {row["draw"] for row in metrics if not row["thinking"]}
    fig, axes = plt.subplots(2, 3, figsize=(13, 7), sharex=True, sharey="row")
    fig.subplots_adjust(
        left=0.085, right=0.98, bottom=0.16, top=0.79, wspace=0.12, hspace=0.32
    )
    fig.patch.set_facecolor("#fff")
    for i, label in enumerate(("All", "Independent", "Dependent")):
        subset = [
            r
            for r in metrics
            if r["draw"] not in incomplete and (not i or int(r["dependent"]) == i - 1)
        ]
        ax, raw = axes[:, i]
        for a in (ax, raw):
            a.spines[:].set_visible(False)
            a.grid(axis="y", color="#dbe3e8", lw=0.8)
            a.set_axisbelow(True)
            a.tick_params(
                length=0, labelsize=10, pad=6, colors="#405062", labelbottom=True
            )
            a.set_xticks(LEVELS)
            a.set_xlim(2.7, 13.3)
        ax.set_title(
            f"{label}  ·  {len({r['draw'] for r in subset})} sets",
            fontsize=12,
            weight="bold",
            pad=12,
            color="#182333",
        )
        ax.axhline(0, lw=1.1, ls="--", color="#556777")
        ax.yaxis.set_major_formatter(PercentFormatter(100, 0))
        raw.yaxis.set_major_formatter(FuncFormatter(lambda x, _: f"{x:,.0f}"))
        raw.set_xlabel("Commands", fontsize=10, labelpad=7)
        for arm, marker, offset in [
            ("P", "^", 0),
            ("F26", "o", -0.22),
            ("F34", "s", 0.22),
        ]:
            values = [
                mean(
                    int(r["thinking"])
                    for r in subset
                    if r["arm"] == arm and int(r["commands"]) == n
                )
                for n in LEVELS
            ]
            raw.plot(
                LEVELS,
                values,
                color=colors[arm],
                marker=marker,
                lw=2,
                ms=6,
                label="English" if arm == "P" else arm,
            )
            if arm == "P":
                continue
            data = [
                r
                for r in levels
                if r["subset"] == label and r["first"] == arm and r["second"] == "P"
            ]
            v, lo, hi = (
                [100 * math.expm1(float(r[k])) for r in data]
                for k in ("effect", "lo", "hi")
            )
            ax.errorbar(
                [x + offset for x in LEVELS],
                v,
                yerr=[[y - l for y, l in zip(v, lo)], [h - y for y, h in zip(v, hi)]],
                capsize=4,
                color=colors[arm],
                marker=marker,
                lw=1.8,
                ms=6,
            )
    axes[1, 0].set_ylim(bottom=0)
    axes[0, 0].set_ylabel("Change vs English", labelpad=8)
    axes[1, 0].set_ylabel("Mean reasoning tokens", labelpad=8)
    fig.text(
        0.04,
        0.935,
        "Grok 4.7 Medium  /  "
        + (
            "Nested rule counts" if folder == ROOT else "Matched dependency replication"
        ),
        fontsize=18,
        weight="bold",
        color="#182333",
    )
    fig.text(
        0.04,
        0.88,
        "Paired geometric changes with pointwise 95% intervals appear above arithmetic means. Below zero means fewer reasoning tokens.",
        fontsize=10,
        color="#405062",
    )
    fig.legend(
        *axes[1, 0].get_legend_handles_labels(),
        loc="lower right",
        bbox_to_anchor=(0.99, 0.015),
        ncol=3,
        frameon=False,
    )
    fig.text(
        0.04,
        0.048,
        "Independent commands use the seed. Dependent commands use the last result.",
        color="#405062",
        fontsize=10,
    )
    fig.savefig(folder / "complexity.png", dpi=160)


if __name__ == "__main__":
    draw()
    draw(ROOT / "matched")
