# Reusable gallstone computational phenotype R1.1
This release candidate contains a frozen, interpretable phenotype combining radiology (S1) and discharge text (S2) as S4=S1 OR S2, plus an ICD comparator (S3), ontology, annotation contracts, validation code, synthetic fixtures, and aggregate study results.
It does **not** contain MIMIC text, identifiers, patient-level labels, real evidence spans, split lists, or a clinical gold standard. Users must obtain source data independently and run the package inside an authorized environment.
## Scope
- Structured portability: technical executability of the frozen ICD concept set in eICU, NWICU, and SICdb.
- Not established: clinical diagnostic accuracy, human-reference validity, independent-hospital text validation, or disease prevalence.
## Quick check
Run `python tests/test_public_smoke.py`. Apply the dataset adapter only after validating the local schema. Missing text returns `UNAVAILABLE`, never a negative classification.
