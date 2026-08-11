# Reproducibility guide

## Reproduction levels

### Level 1: public phenotype checks

No clinical data are required.

```bash
python phenotype_package/tests/test_public_smoke.py
python phenotype_package/phenotype/unit_tests.py
python phenotype_package/config/concept_set_tests.py
```

Expected terminal messages include `PUBLIC_SMOKE_PASS 12`, `unit tests: 14/14 passed`, and the concept-set PASS result.

### Level 2: aggregate-result and figure verification

No patient-level data are required.

```bash
python tests/test_aggregate_invariants.py
python src/figures/build_figures.py --output reproduced_figures
```

The invariant test independently checks the primary confusion matrix, the historical operational denominator, the paired OR-rule direction, and the three S4-ICD discordance layers. The figure script reads only checked aggregate CSV/JSON files.

### Level 3: patient-level corrective audit

This level requires an authorized parquet with one row per locked-test patient. Required columns are:

| Column | Meaning |
|---|---|
| `reference_label` | Frozen operational binary label. |
| `reference_T1` | Frozen state. |
| `pred_S1`, `pred_S2`, `pred_S4` | Frozen patient-level rule predictions. |
| `rad_avail`, `dis_avail` | Target-source availability states. |
| `sampling_layer`, `sampling_probability` | Realized review arm and inclusion probability. |
| `anchor_year_group` | Deidentified early/late internal group. |
| `prob_tfidf_lr` | Frozen exploratory model probability. |

Run:

```bash
python src/analysis/availability_aware_reanalysis.py \
  --input /authorized/path/test_predictions_all.parquet \
  --output results/reanalysis_run
```

The script writes only aggregate CSV/JSON outputs. It does not modify predictions, labels, splits, rules, or thresholds.

## Published checkpoints

- Primary availability-eligible population: `n=393`, TP/FP/FN/TN `161/32/40/160`.
- Historical all-test operational population: `n=482`, TP/FP/FN/TN `161/32/40/249`.
- Dual-source population: `n=342`, TP/FP/FN/TN `143/29/38/132`.
- S4-ICD discordance: `42.5%` in all 482, `30.3%` with at least one source, and `31.6%` with both sources.
- Corrected paired differences: S4-S1 sensitivity `+0.260`, specificity `-0.081`; S4-S2 sensitivity `+0.122`, specificity `-0.062`.

## What this repository cannot reproduce publicly

The repository cannot reconstruct source clinical text, patient selection, labels, or patient-level bootstrap samples without the controlled datasets. The public aggregate files support numerical audit and figure regeneration, not independent reconstruction of the restricted cohort from raw MIMIC data.
