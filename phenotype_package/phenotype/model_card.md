# model_card.md - stage5 optional model (EXPLORATORY ONLY, NOT in main phenotype)
model: TF-IDF (word 1-2 gram, min_df=2, max_features=50000, sublinear_tf) + LogisticRegression (C=1.0, class_weight=balanced)
frozen_date_utc: 2026-08-09T21:26:15Z
## Decision (per frozen criterion)
The complex model is NOT included in the main phenotype.
Frozen rule: '若复杂模型相对规则基线的主要指标增益CI跨越0、校准明显恶化、外推不稳定或不可重现，则不纳入主表型，仅作为探索性附录。'
## Evidence (locked test set, single evaluation, n=482)
| metric | rule baseline (S1_OR_S2) | TF-IDF+LR (thr=0.500) |
|---|---|---|
| sensitivity | 0.801 | 0.866 |
| specificity | 0.886 | 0.630 |
| PPV | 0.834 | 0.626 |
| AUROC | - | 0.854 |
| AUPRC | - | 0.791 |
| Brier | - | 0.165 |
| ECE (dev, 8 bins) | - | 0.132 |
## Why excluded
1. PPV dropped 0.834 -> 0.626 (-0.208); specificity 0.886 -> 0.630 (FP 32 -> 104)
2. Calibration poor: ECE 0.132, Brier 0.165
3. Rule baseline is fully interpretable with evidence spans; model offers no auditable trace
## Intended use
Exploratory appendix only; documented for reproducibility; NOT part of phenotype package v1.
## Data & leakage controls
- All preprocessing (vectorizer) fit on dev fold only; GroupKFold by local_patient_id inside dev
- Same patient documents never split across folds
- Threshold selected on tune only (sens>=0.90 max PPV); test opened once
