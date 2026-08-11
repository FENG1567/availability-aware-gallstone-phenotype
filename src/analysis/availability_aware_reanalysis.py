#!/usr/bin/env python3
"""Post-test reporting audit for the JAMIA submission revision.

Reads frozen Stage 6 patient-level predictions without modifying any Stage 1-9
release. Writes aggregate, non-identifying results only.
"""
from __future__ import annotations

import json
import math
import os
import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import binomtest
from sklearn.calibration import calibration_curve
from sklearn.metrics import average_precision_score, brier_score_loss, roc_auc_score


SOURCE: Path
OUT: Path
SEED = 20260811
N_BOOT = 20000
Z = 1.959963984540054


def wilson(x: float, n: float) -> tuple[float, float]:
    if n <= 0:
        return (math.nan, math.nan)
    p = x / n
    den = 1 + Z * Z / n
    center = (p + Z * Z / (2 * n)) / den
    half = Z * math.sqrt(p * (1 - p) / n + Z * Z / (4 * n * n)) / den
    return center - half, center + half


def confusion(y: np.ndarray, p: np.ndarray, w: np.ndarray | None = None) -> dict:
    if w is None:
        w = np.ones(len(y), dtype=float)
    tp = float(w[(y == 1) & (p == 1)].sum())
    fp = float(w[(y == 0) & (p == 1)].sum())
    fn = float(w[(y == 1) & (p == 0)].sum())
    tn = float(w[(y == 0) & (p == 0)].sum())
    return {"tp": tp, "fp": fp, "fn": fn, "tn": tn}


def metrics_from_cm(cm: dict) -> dict:
    tp, fp, fn, tn = (cm[k] for k in ("tp", "fp", "fn", "tn"))
    div = lambda a, b: a / b if b else math.nan
    sens = div(tp, tp + fn)
    spec = div(tn, tn + fp)
    ppv = div(tp, tp + fp)
    npv = div(tn, tn + fn)
    acc = div(tp + tn, tp + fp + fn + tn)
    f1 = div(2 * tp, 2 * tp + fp + fn)
    lrp = div(sens, 1 - spec)
    lrn = div(1 - sens, spec)
    return {
        "sensitivity": sens,
        "specificity": spec,
        "ppv": ppv,
        "npv": npv,
        "accuracy": acc,
        "f1": f1,
        "lr_positive": lrp,
        "lr_negative": lrn,
    }


def performance_row(name: str, d: pd.DataFrame, pred: str = "pred_S4") -> dict:
    y = d["reference_label"].to_numpy(int)
    p = d[pred].to_numpy(int)
    cm = confusion(y, p)
    met = metrics_from_cm(cm)
    row = {
        "population": name,
        "n": len(d),
        "reference_positive": int(y.sum()),
        "reference_nonpositive": int((y == 0).sum()),
        "predicted_positive": int(p.sum()),
        **{k: int(v) for k, v in cm.items()},
        **met,
    }
    for metric, num, den in [
        ("sensitivity", cm["tp"], cm["tp"] + cm["fn"]),
        ("specificity", cm["tn"], cm["tn"] + cm["fp"]),
        ("ppv", cm["tp"], cm["tp"] + cm["fp"]),
        ("npv", cm["tn"], cm["tn"] + cm["fn"]),
        ("accuracy", cm["tp"] + cm["tn"], len(d)),
    ]:
        lo, hi = wilson(num, den)
        row[f"{metric}_ci_lower"] = lo
        row[f"{metric}_ci_upper"] = hi

    rng = np.random.default_rng(SEED + len(name))
    vals = {"f1": [], "lr_positive": [], "lr_negative": []}
    for _ in range(N_BOOT):
        idx = rng.integers(0, len(d), len(d))
        m = metrics_from_cm(confusion(y[idx], p[idx]))
        for key in vals:
            if np.isfinite(m[key]):
                vals[key].append(m[key])
    for key, value in vals.items():
        row[f"{key}_ci_lower"], row[f"{key}_ci_upper"] = np.quantile(value, [0.025, 0.975])
    return row


def weighted_metrics(d: pd.DataFrame, weights: np.ndarray) -> dict:
    y = d["reference_label"].to_numpy(int)
    p = d["pred_S4"].to_numpy(int)
    cm = confusion(y, p, weights)
    out = metrics_from_cm(cm)
    out["reference_positive_fraction"] = float(np.sum(weights * y) / np.sum(weights))
    out["predicted_positive_fraction"] = float(np.sum(weights * p) / np.sum(weights))
    out["ess"] = float(np.sum(weights) ** 2 / np.sum(weights ** 2))
    return out


def weighted_bootstrap(d: pd.DataFrame, weights: np.ndarray, n_boot: int = 5000) -> dict:
    rng = np.random.default_rng(SEED)
    groups = [np.flatnonzero(d["sampling_layer"].to_numpy() == layer) for layer in sorted(d["sampling_layer"].unique())]
    keys = ["sensitivity", "specificity", "ppv", "npv", "accuracy", "f1", "reference_positive_fraction", "predicted_positive_fraction", "ess"]
    values = {k: [] for k in keys}
    for _ in range(n_boot):
        idx = np.concatenate([rng.choice(g, size=len(g), replace=True) for g in groups])
        m = weighted_metrics(d.iloc[idx], weights[idx])
        for k in keys:
            if np.isfinite(m[k]):
                values[k].append(m[k])
    return {k: [float(x) for x in np.quantile(v, [0.025, 0.975])] for k, v in values.items()}


def paired_row(d: pd.DataFrame, comparator: str) -> dict:
    y = d["reference_label"].to_numpy(int)
    a = d["pred_S4"].to_numpy(int)
    b = d[comparator].to_numpy(int)
    out = {"comparison": f"S4_minus_{comparator.replace('pred_', '')}", "n": len(d)}
    for label, mask, kind in [("reference_positive", y == 1, "sensitivity"), ("reference_nonpositive", y == 0, "specificity")]:
        aa, bb = a[mask], b[mask]
        both_pos = int(np.sum((aa == 1) & (bb == 1)))
        a_only = int(np.sum((aa == 1) & (bb == 0)))
        b_only = int(np.sum((aa == 0) & (bb == 1)))
        both_neg = int(np.sum((aa == 0) & (bb == 0)))
        n = len(aa)
        if kind == "sensitivity":
            diff = (a_only - b_only) / n
        else:
            diff = (b_only - a_only) / n
        out.update({
            f"{kind}_denominator": n,
            f"{kind}_both_positive": both_pos,
            f"{kind}_s4_only_positive": a_only,
            f"{kind}_comparator_only_positive": b_only,
            f"{kind}_both_negative": both_neg,
            f"{kind}_difference": diff,
            f"{kind}_mcnemar_p": float(binomtest(a_only, a_only + b_only, 0.5).pvalue) if a_only + b_only else 1.0,
        })
    rng = np.random.default_rng(SEED + (1 if comparator.endswith("S1") else 2))
    sdiff, pdiff = [], []
    for _ in range(N_BOOT):
        idx = rng.integers(0, len(d), len(d))
        yy, aa, bb = y[idx], a[idx], b[idx]
        pos, neg = yy == 1, yy == 0
        if pos.sum():
            sdiff.append(float(aa[pos].mean() - bb[pos].mean()))
        if neg.sum():
            pdiff.append(float((1 - aa[neg]).mean() - (1 - bb[neg]).mean()))
    out["sensitivity_ci_lower"], out["sensitivity_ci_upper"] = np.quantile(sdiff, [0.025, 0.975])
    out["specificity_ci_lower"], out["specificity_ci_upper"] = np.quantile(pdiff, [0.025, 0.975])
    return out


def temporal_rows(d: pd.DataFrame) -> tuple[list[dict], dict]:
    rows = [performance_row(f"anchor_{g}", d[d["anchor_year_group"] == g]) for g in ["early", "late"]]
    rng = np.random.default_rng(SEED + 99)
    early = d[d["anchor_year_group"] == "early"]
    late = d[d["anchor_year_group"] == "late"]
    diffs = {"sensitivity": [], "specificity": []}
    for _ in range(N_BOOT):
        e = early.iloc[rng.integers(0, len(early), len(early))]
        l = late.iloc[rng.integers(0, len(late), len(late))]
        me = metrics_from_cm(confusion(e.reference_label.to_numpy(int), e.pred_S4.to_numpy(int)))
        ml = metrics_from_cm(confusion(l.reference_label.to_numpy(int), l.pred_S4.to_numpy(int)))
        for k in diffs:
            if np.isfinite(me[k]) and np.isfinite(ml[k]):
                diffs[k].append(me[k] - ml[k])
    out = {}
    for k, v in diffs.items():
        out[f"{k}_difference_early_minus_late"] = rows[0][k] - rows[1][k]
        out[f"{k}_ci_lower"], out[f"{k}_ci_upper"] = np.quantile(v, [0.025, 0.975])
    return rows, out


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Reproduce the availability-aware aggregate audit from an authorized patient-level input parquet."
    )
    parser.add_argument(
        "--input",
        required=True,
        type=Path,
        help="Path to the restricted patient-level test prediction parquet. This file is not distributed.",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("results/reanalysis_run"),
        help="Directory for non-identifying aggregate outputs.",
    )
    return parser.parse_args()


def main() -> None:
    global SOURCE, OUT
    args = parse_args()
    SOURCE = args.input.expanduser().resolve()
    OUT = args.output.expanduser().resolve()
    if not SOURCE.is_file():
        raise FileNotFoundError(f"Restricted input parquet not found: {SOURCE}")
    OUT.mkdir(parents=True, exist_ok=True)
    d = pd.read_parquet(SOURCE)
    d["availability_state"] = np.select(
        [
            (d.rad_avail == "present") & (d.dis_avail == "present"),
            (d.rad_avail == "present") & (d.dis_avail != "present"),
            (d.rad_avail != "present") & (d.dis_avail == "present"),
        ],
        ["both_present", "radiology_only", "discharge_only"],
        default="both_unavailable",
    )
    at_least_one = d[d.availability_state != "both_unavailable"].copy()
    dual = d[d.availability_state == "both_present"].copy()
    explicit = d[d.reference_T1.isin(["positive", "negative"])].copy()
    explicit_available = explicit[explicit.availability_state != "both_unavailable"].copy()

    perf = [
        performance_row("all_sampled_operational_binary", d),
        performance_row("at_least_one_target_text_primary", at_least_one),
        performance_row("both_target_texts", dual),
        performance_row("explicit_positive_or_negative_states", explicit),
        performance_row("explicit_states_and_at_least_one_text", explicit_available),
    ]
    pd.DataFrame(perf).to_csv(OUT / "availability_aware_performance.csv", index=False)

    mapping = d.groupby(["reference_T1", "reference_label"], dropna=False).size().reset_index(name="n")
Mapping["operational_meaning"] = mapping.reference_label.map({1: "positive", 0: "nonpositive; Not disease-negative"})
    mapping.to_csv(OUT / "binary_reference_mapping.csv", index=False)

    cross = d.groupby(["availability_state", "reference_T1", "pred_S4"], dropna=False).size().reset_index(name="n")
    cross.to_csv(OUT / "availability_reference_prediction_crosstab.csv", index=False)
    state_rates = d.groupby("reference_T1").agg(n=("reference_T1", "size"), s4_positive=("pred_S4", "sum"))
    state_rates["s4_positive_fraction"] = state_rates.s4_positive / state_rates.n
    state_rates.reset_index().to_csv(OUT / "state_specific_detection.csv", index=False)

    raw_w = 1.0 / d.sampling_probability.to_numpy(float)
    weighted_rows = []
    for population, frame in [("all_sampled_operational_binary", d), ("at_least_one_target_text_primary", at_least_one)]:
        w = 1.0 / frame.sampling_probability.to_numpy(float)
        cutsets = {
            "none": w,
            "p1_p99": np.clip(w, *np.quantile(w, [0.01, 0.99])),
            "p5_p95": np.clip(w, *np.quantile(w, [0.05, 0.95])),
        }
        for truncation, ww in cutsets.items():
            m = weighted_metrics(frame, ww)
            row = {"population": population, "truncation": truncation, "n": len(frame), "weight_min": float(ww.min()), "weight_max": float(ww.max()), **m}
            if truncation == "none":
                ci = weighted_bootstrap(frame, ww)
                for k, (lo, hi) in ci.items():
                    row[f"{k}_ci_lower"] = lo
                    row[f"{k}_ci_upper"] = hi
            weighted_rows.append(row)
    pd.DataFrame(weighted_rows).to_csv(OUT / "weighted_performance_reaudit.csv", index=False)

    layer = d.groupby("sampling_layer").agg(test_n=("sampling_layer", "size"), sampling_probability=("sampling_probability", "first"))
    layer["inverse_probability_weight"] = 1 / layer.sampling_probability
    layer.reset_index().to_csv(OUT / "test_sampling_layers.csv", index=False)

    paired = [paired_row(dual, "pred_S1"), paired_row(dual, "pred_S2")]
    pd.DataFrame(paired).to_csv(OUT / "corrected_paired_comparisons_with_ci.csv", index=False)

    temporal, temporal_diff = temporal_rows(d)
    pd.DataFrame(temporal).to_csv(OUT / "temporal_group_performance_complete.csv", index=False)
    pd.DataFrame([temporal_diff]).to_csv(OUT / "temporal_group_differences.csv", index=False)

    prob = d.prob_tfidf_lr.to_numpy(float)
    y = d.reference_label.to_numpy(int)
    frac_pos, mean_pred = calibration_curve(y, prob, n_bins=10, strategy="uniform")
    ece_unweighted_bins = float(np.mean(np.abs(frac_pos - mean_pred)))
    edges = np.linspace(0, 1, 11)
    bin_id = np.clip(np.digitize(prob, edges[1:-1], right=False), 0, 9)
    ece_weighted = 0.0
    calibration_rows = []
    for b in range(10):
        mask = bin_id == b
        if not mask.any():
            continue
        gap = abs(float(y[mask].mean() - prob[mask].mean()))
        ece_weighted += mask.mean() * gap
        calibration_rows.append({"bin": b + 1, "n": int(mask.sum()), "mean_probability": float(prob[mask].mean()), "observed_fraction": float(y[mask].mean()), "absolute_gap": gap})
    pd.DataFrame(calibration_rows).to_csv(OUT / "tfidf_test_calibration_10bins.csv", index=False)
    model = {
        "n": len(d),
        "auroc": float(roc_auc_score(y, prob)),
        "auprc": float(average_precision_score(y, prob)),
        "brier": float(brier_score_loss(y, prob)),
        "test_ece_original_unweighted_mean_across_nonempty_10_bins": ece_unweighted_bins,
        "test_ece_sample_weighted_10_equal_width_bins": float(ece_weighted),
        "development_ece_reported_in_frozen_model_card": 0.132,
        "development_ece_bins": 8,
        "interpretation": "0.127 and 0.132 refer to different splits/binning; they must not be presented as the same estimand.",
    }
    (OUT / "tfidf_metric_reconciliation.json").write_text(json.dumps(model, indent=2), encoding="utf-8")

    summary = {
        "source": str(SOURCE),
        "source_mtime": SOURCE.stat().st_mtime,
        "seed": SEED,
        "bootstrap_replicates_unweighted": N_BOOT,
        "bootstrap_replicates_weighted": 5000,
        "n_all": len(d),
        "n_at_least_one": len(at_least_one),
        "n_dual": len(dual),
        "n_both_unavailable": int((d.availability_state == "both_unavailable").sum()),
        "n_explicit_states": len(explicit),
        "files": sorted(p.name for p in OUT.iterdir()),
    }
    (OUT / "reanalysis_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
