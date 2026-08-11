# Data and privacy boundaries

## Public materials in this repository

- phenotype ontology, dictionary, rules and concept sets;
- schemas and patient-split generator;
- annotation and adjudication instructions;
- fully synthetic fixtures;
- non-identifying aggregate performance, sampling, calibration and discordance tables;
- scripts for aggregate reanalysis and figure regeneration.

## Materials that must remain outside GitHub

- MIMIC or other source clinical text;
- `subject_id`, `hadm_id`, `note_id`, or reversible mappings;
- real evidence snippets or document excerpts;
- patient-level labels, predictions, sampling records or split lists;
- restricted parquet, feather, pickle, database dump or cache files;
- credentials, access tokens, SSH configuration, server names or local absolute paths.

Synthetic identifiers such as `SYN001` and generic schema fields such as `local_patient_id` are interface placeholders, not real patient identifiers.

## Access routes

| Material | Access route |
|---|---|
| MIMIC-IV and MIMIC-IV-Note | Third-party credentialed access through the data custodian. |
| eICU, NWICU, SICdb and HiRID | According to each database custodian's access terms. |
| Public phenotype package and aggregate tables | GitHub release; archive a tagged release in a DOI-granting repository when ready. |
| Patient-level study inputs and outputs | Not redistributed; rerun only inside an authorized environment. |

Before public release, inspect the complete Git history as well as the current working tree. Deleting a secret or restricted file from the latest commit does not remove it from earlier commits.

The MIT License applies only to original software in this repository. It does not grant rights to MIMIC data, any other third-party database content, clinical text, identifiers, or restricted patient-level derivatives.
