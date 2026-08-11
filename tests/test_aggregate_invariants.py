#!/usr/bin/env python3
import csv
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def rows(path):
    with path.open(encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def find(items, key, value):
    return next(row for row in items if row[key] == value)


performance = rows(ROOT / "results/main_tables/table3_performance.csv")
primary = find(performance, "Population", "Primary: at least one source")
historical = find(performance, "Population", "Historical all-test operational")
dual = find(performance, "Population", "Dual-source")

assert primary["n"] == "393"
assert primary["TP/FP/FN/TN"] == "161/32/40/160"
assert primary["Sensitivity"].startswith("0.801")
assert primary["Specificity"].startswith("0.833")
assert historical["n"] == "482"
assert historical["TP/FP/FN/TN"] == "161/32/40/249"
assert historical["Specificity"].startswith("0.886")
assert dual["n"] == "342"
assert dual["TP/FP/FN/TN"] == "143/29/38/132"

paired = rows(ROOT / "results/main_tables/table4_paired_comparisons.csv")
expected = {
    ("S4-S1", "Sensitivity"): "+0.260",
    ("S4-S1", "Specificity"): "-0.081",
    ("S4-S2", "Sensitivity"): "+0.122",
    ("S4-S2", "Specificity"): "-0.062",
}
for row in paired:
    assert row["Difference"] == expected[(row["Contrast"], row["Metric"])]

discordance = rows(ROOT / "results/supplementary_tables/table_s14.csv")
for row in discordance:
    total = sum(int(row[k]) for k in ["S4+/S3+", "S4+/S3-", "S4-/S3+", "S4-/S3-"])
    assert total == int(row["n"])
assert find(discordance, "Layer", "Coarse all-state operational table")["Discordance"] == "42.5%"
assert find(discordance, "Layer", "At least one target source")["Discordance"] == "30.3%"
assert find(discordance, "Layer", "Both target sources")["Discordance"] == "31.6%"

print("AGGREGATE_INVARIANTS_PASS")
