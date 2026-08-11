# development_log.md - stage5 (frozen R1)
frozen_date_utc: 2026-08-09T21:26:15Z

## Key decisions
1. Dictionary D1: 41 terms; bare 'stone/stones' included with mandatory exclusion-context filtering;
   added bladder/salivary stone exclusions after self-test failures (renal-only was insufficient).
2. Rule engine self-test: 11/11 -> 13/13 after fixes (unit_tests.py covers 14 cases).
3. S1 variant comparison (dev, n=1484, vs reference standard):
   - impression_only: sens 0.287 spec 0.986
   - findings+impression: sens 0.427 spec 0.978
   - full report: sens 0.487 spec 0.947
   -> full report chosen (sensitivity priority); variants reported in sensitivity analyses.
4. S2 variant comparison (dev):
   - diagnosis_only: sens 0.267 spec 0.990
   - diag+course: sens 0.272 spec 0.989
   - full discharge: sens 0.757 spec 0.941
   -> full text chosen; hospital-course-only near-zero sensitivity noted (section headers absent in many summaries).
5. Composite S1_OR_S2 (main rule phenotype): dev sens 0.898 spec 0.909 PPV 0.884 NPV 0.920 acc 0.904.
6. Weak supervision (label_functions.py) used only for candidate/priority; never as reference.
7. Model comparison (locked test, n=482):
   rule baseline sens 0.801/PPV 0.834 vs TF-IDF+LR (thr 0.5) sens 0.866/PPV 0.626.
   Per frozen criterion: PPV drop -0.208, ECE 0.132 -> model EXCLUDED from main phenotype (exploratory appendix only).
8. Threshold: rules are hard-rule (no threshold); model threshold 0.500 exploratory only.
9. Leakage controls: patient-level split (60/20/20 subject-hash); vectorizer fit on dev fold only;
   GroupKFold by subject; test opened once after freezing thresholds.

## Evidence trail
- rule_predictions.csv (2456 rows), model_comparison_summary.json, stage5_qc_report.tsv

## R1 -> R1.1 change record
- Change: NEG rule excludes 'no change'/'no interval change'/'unchanged'/'stable' comparison context.
- Rationale: comparison statements are not stone negations; found via dev self-test (unit test case 14), NOT via test-set feedback.
- Impact (dev, S1_OR_S2): sens 0.898 -> 0.900; spec 0.909; PPV 0.884 (n=1484).
- Locked test (R1.1, single evaluation): sens 0.801 spec 0.886 PPV 0.834 (tp=161 fp=32 fn=40 tn=249, n=482).
- Model comparison unchanged (model fitted on R1-era features; rule change affects rule baseline only).
