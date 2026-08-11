# Availability-aware gallstone computational phenotype (R1.1)
This repository contains the public, non-identifying materials for the manuscript **“An availability-aware computational phenotype for gallstone disease using radiology and discharge text: Reference evaluation and ICD discordance in MIMIC-IV.”**
The release supports three distinct tasks:
1. execute the frozen radiology and discharge-text phenotype on locally authorized data;
2. inspect and verify the published aggregate results;
3. regenerate the five manuscript figures from checked aggregate tables.
It does not contain MIMIC clinical text, patient identifiers, patient-level labels or predictions, split lists, real evidence spans, or a clinical gold standard. Full patient-level reanalysis requires independent credentialed access to the source databases and must run inside an authorized environment.
## Repository layout
```text
phenotype_package/                 Frozen ontology, dictionary, rules, schemas,
                                   annotation contracts, synthetic fixtures and tests
src/analysis/                      Availability-aware patient-level reanalysis script
src/figures/                       Figure regeneration from public aggregate tables
results/aggregate_reanalysis/      Checked non-identifying aggregate outputs
results/main_tables/               Source CSVs for manuscript Tables 1-4
results/supplementary_tables/      Source CSVs for Tables S1-S22
outputs/figures/                   Reference PNG and PDF figure outputs
tests/                             Aggregate-result invariants
environment.yml                   Reproducible Conda environment
requirements.txt                  Equivalent pip dependency list
REPRODUCIBILITY.md                 Tiered reproduction instructions
DATA_AND_PRIVACY.md                Data-use and non-disclosure boundaries
```
## Quick start without restricted data
```bash
conda env create -f environment.yml
conda activate gallstone-phenotype-r1-1
python phenotype_package/tests/test_public_smoke.py
python phenotype_package/phenotype/unit_tests.py
python phenotype_package/config/concept_set_tests.py
python tests/test_aggregate_invariants.py
python tools/rebuild_checksums.py --check
python src/figures/build_figures.py \
  --tables results/main_tables \
  --supplementary results/supplementary_tables \
  --aggregate results/aggregate_reanalysis \
  --output reproduced_figures
```
These commands validate the public interface, run the 14 synthetic rule tests, validate the ICD concept set, check the manuscript aggregate invariants, and regenerate Figures 1-5.
## Authorized patient-level reanalysis
The following command requires the restricted patient-level prediction parquet. The input is deliberately not distributed.
```bash
python src/analysis/availability_aware_reanalysis.py \
  --input /authorized/path/test_predictions_all.parquet \
  --output results/reanalysis_run
```
The required columns and expected outputs are documented in `REPRODUCIBILITY.md`. Do not commit the restricted input or any derived patient-level file.
## Interpretation boundary
The reported phenotype metrics quantify classification against the study's operational proxy reference standard; they are not estimates of clinical diagnostic accuracy against an independent clinical gold standard. Analyses in eICU, NWICU, and SICdb assess whether the frozen structured ICD concept set can be executed in different data models. They do not constitute external validation of the radiology and discharge-text phenotype. HiRID is reported as not applicable because the required diagnosis and target-text fields are unavailable. Missing target text is represented as `UNAVAILABLE`, not as a negative phenotype result.

## Data and code availability
MIMIC-IV, MIMIC-IV-Note, eICU, NWICU, SICdb, and HiRID remain subject to their custodians' access conditions. This repository redistributes only code, schemas, synthetic examples, and non-identifying aggregate results. See `DATA_AND_PRIVACY.md` before use.
## Citation and licence
Citation metadata are provided in `CITATION.cff`. Original software in this repository is released under the MIT License; see `LICENSE`. That license does not apply to MIMIC data, other third-party databases, clinical text, or restricted patient-level derivatives.
