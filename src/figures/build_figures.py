#!/usr/bin/env python3
from __future__ import annotations

import argparse
import csv
import json
import re
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def find(rows: list[dict[str, str]], key: str, value: str) -> dict[str, str]:
    return next(row for row in rows if row[key] == value)


def number(text: str) -> int:
    match = re.search(r"[\d,]+", text)
    if not match:
        raise ValueError(f"No integer in {text!r}")
    return int(match.group(0).replace(",", ""))


def estimate(text: str) -> tuple[float, float, float]:
    values = [float(x) for x in re.findall(r"\d+\.\d+", text)]
    if len(values) < 3:
        raise ValueError(f"Expected estimate and CI in {text!r}")
    return values[0], values[1], values[2]


def save(fig, output: Path, stem: str) -> None:
    fig.tight_layout()
    fig.savefig(output / f"{stem}.png", dpi=300, bbox_inches="tight")
    fig.savefig(output / f"{stem}.pdf", bbox_inches="tight")
    plt.close(fig)


def main() -> None:
    parser = argparse.ArgumentParser(description="Regenerate manuscript Figures 1-5 from public aggregate tables.")
    parser.add_argument("--tables", type=Path, default=Path("results/main_tables"))
    parser.add_argument("--supplementary", type=Path, default=Path("results/supplementary_tables"))
    parser.add_argument("--aggregate", type=Path, default=Path("results/aggregate_reanalysis"))
    parser.add_argument("--output", type=Path, default=Path("reproduced_figures"))
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)

    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "axes.titlesize": 11})
    blue, teal, orange, gray, red = "#1F4E79", "#2A9D8F", "#E9C46A", "#6C757D", "#C44E52"

    cohort = read_csv(args.tables / "table1_cohort.csv")
    valid = find(cohort, "Stage", "Valid adult universe")
    candidate = find(cohort, "Stage", "Patient-level candidate frame")
    reviewed = find(cohort, "Stage", "Reviewed sample")
    primary = find(cohort, "Stage", "Primary locked test")
    dual = find(cohort, "Stage", "Dual-source locked test")
    split = [number(x) for x in re.findall(r"[\d,]+", reviewed["Definition"])]

    fig, ax = plt.subplots(figsize=(8.5, 5.5))
    ax.axis("off")
    boxes = [
        (0.05, .78, .26, .13, f"Valid adult universe\n{valid['Admissions']} admissions\n{valid['Patients']} patients"),
        (.38, .78, .26, .13, f"Candidate frame\n{candidate['Patients']} patients\none index admission each"),
        (.71,.78,.24,.13, f"reviewed\n{reviewed['Patients']} patients"),
        (.09, .45, .24, .13, f"Development\n{split[0]:,} reviewed"),
        (.38, .45, .24, .13, f"Tuning\n{split[1]:,} reviewed"),
        (.67, .45, .24, .13, f"Locked test\n{split[2]:,} reviewed"),
        (.23, .13, .24, .13, f"Primary\n{primary['Patients']} with >=1 source"),
        (.55, .13, .24, .13, f"Dual source\n{dual['Patients']} with both sources"),
    ]
    for x, y, w, h, text in boxes:
        ax.add_patch(plt.Rectangle((x, y), w, h, facecolor="#EAF2F8", edgecolor=blue, lw=1.5))
        ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=9)
    arrows = [((.31, .845), (.38, .845)), ((.64, .845), (.71, .845)), ((.83, .78), (.79, .58)), ((.83, .78), (.50, .58)), ((.83, .78), (.21, .58)), ((.79, .45), (.42, .26)), ((.79, .45), (.67, .26))]
    for start, end in arrows:
        ax.annotate("", xy=end, xytext=start, arrowprops=dict(arrowstyle="->", color=gray, lw=1.3))
    ax.text(.5, .02, "Units are shown inside each node; arrows denote selection, not disease prevalence.", ha="center", color=gray)
    save(fig, args.output, "figure1_flow")

    performance = read_csv(args.tables / "table3_performance.csv")
    populations = [
        ("Primary unweighted", "Primary: at least one source"),
        ("Primary weighted", "Primary Hajek weighted"),
        ("Historical all-test", "Historical all-test operational"),
        ("Dual-source", "Dual-source"),
    ]
    metrics = ["Sensitivity", "Specificity", "PPV"]
    fig, axes = plt.subplots(1, 3, figsize=(9, 4.8), sharey=True)
    y = np.arange(len(populations))[::-1]
    for ax, metric in zip(axes, metrics):
        triplets = [estimate(find(performance, "Population", key)[metric]) for _, key in populations]
        values = np.array([x[0] for x in triplets])
        low = np.array([x[1] for x in triplets])
        high = np.array([x[2] for x in triplets])
        ax.errorbar(values, y, xerr=[values - low, high - values], fmt="o", color=blue, ecolor=teal, capsize=3)
        ax.axvline(.8, color="#BBBBBB", ls="--", lw=.8)
        ax.set_xlim(.6, .95)
        ax.set_title(metric)
        ax.grid(axis="x", alpha=.2)
        if ax is axes[0]:
            ax.set_yticks(y, [label for label, _ in populations])
    fig.suptitle("Availability-aware performance relative to the operational reference", y=1.02)
    save(fig, args.output, "figure2_performance")

    mapping = read_csv(args.aggregate / "binary_reference_mapping.csv")
    order = ["positive", "unmentionable", "negative", "postop_only", "historical_only", "indeterminate"]
    labels = ["Positive", "Unmentionable", "Explicit negative", "Postoperative only", "Historical only", "Indeterminate"]
    counts = [int(find(mapping, "reference_T1", key)["n"]) for key in order]
    summary = json.loads((args.aggregate / "reanalysis_summary.json").read_text(encoding="utf-8"))
    availability = [summary["n_at_least_one"], summary["n_dual"], summary["n_both_unavailable"], 14]
    availability_labels = ["At least one source", "Both sources", "Neither source", "Text present, no mention"]
    colors = [teal, gray, blue, orange, "#8E6C8A", red]
    fig, axes = plt.subplots(1, 2, figsize=(9, 4.5))
    axes[0].barh(labels[::-1], counts[::-1], color=colors[::-1])
    axes[0].set_title("Locked-test states (n=482)")
    axes[0].set_xlabel("Patients")
    for i, value in enumerate(counts[::-1]):
        axes[0].text(value + 3, i, str(value), va="center", fontsize=8)
    axes[1].barh(availability_labels[::-1], availability[::-1], color=[orange, red, blue, teal][::-1])
    axes[1].set_title("Target-text information states")
    axes[1].set_xlabel("Patients")
    for i, value in enumerate(availability[::-1]):
        axes[1].text(value + 5, i, str(value), va="center", fontsize=8)
    fig.suptitle("Reference states and text availability are not interchangeable", y=1.02)
    save(fig, args.output, "figure3_states_availability")

    discordance = read_csv(args.supplementary / "table_s14.csv")
    layers = ["Coarse all-state operational table", "At least one target source", "Both target sources"]
    labels = [f"All states\nn={find(discordance, 'Layer', layers[0])['n']}", f">=1 source\nn={find(discordance, 'Layer', layers[1])['n']}", f"Both sources\nn={find(discordance, 'Layer', layers[2])['n']}"]
    rates = [float(find(discordance, "Layer", x)["Discordance"].rstrip("%")) for x in layers]
    kappas = [float(find(discordance, "Layer", x)["Kappa"]) for x in layers]
    fig, ax = plt.subplots(figsize=(7, 4.5))
    bars = ax.bar(labels, rates, color=[gray, teal, blue], width=.62)
    ax.set_ylabel("S4-ICD discordance (%)")
    ax.set_ylim(0, 50)
    for bar, rate, kappa in zip(bars, rates, kappas):
        ax.text(bar.get_x() + bar.get_width() / 2, rate + 1, f"{rate:.1f}%\nkappa={kappa:.3f}", ha="center", va="bottom")
    ax.set_title("Discordance depends on the availability denominator")
    ax.text(.5, -.18, "Different rows use different state handling; differences are descriptive, not causal.", transform=ax.transAxes, ha="center", color=gray)
    save(fig, args.output, "figure4_missingness")

    portability = read_csv(args.supplementary / "table_s21.csv")
    databases = ["eICU", "NWICU", "SICdb"]
    matches = [number(find(portability, "Database", db)["Concept matches"]) for db in databases]
    patients = [number(find(portability, "Database", db)["Patient/admission/stay"]) for db in databases]
    fig, axes = plt.subplots(1, 2, figsize=(8.5, 4.5))
    axes[0].bar(databases, matches, color=[blue, teal, orange])
    axes[0].set_title("Matching tokens or rows")
    axes[0].set_ylabel("Database-specific count")
    axes[1].bar(databases, patients, color=[blue, teal, orange])
    axes[1].set_title("Unique patients")
    axes[1].set_ylabel("Patients")
    for ax, values in zip(axes, [matches, patients]):
        for i, value in enumerate(values):
            ax.text(i, value + max(values) * .025, f"{value:,}", ha="center")
    fig.suptitle("Structured ICD concept-set technical executability", y=1.02)
    fig.text(.5, .01, "HiRID: NOT_APPLICABLE (required diagnosis modality absent). No external text validation was performed.", ha="center", color=gray)
    save(fig, args.output, "figure5_portability")

    print(f"FIGURES_REGENERATED {args.output.resolve()}")


if __name__ == "__main__":
    main()
