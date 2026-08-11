#!/usr/bin/env python3
"""Portable public entry points. No private identifiers or MIMIC text are bundled."""
from rules_engine import classify_document
PHENOTYPE_VERSION="R1.1"
def run_radiology_phenotype(text):
    return classify_document(text or "", "radiology")
def run_discharge_phenotype(text):
    return classify_document(text or "", "discharge")
def run_icd_concept_set(raw_code):
    code=(raw_code or "").replace(".","").upper().strip()
    return {"S3":int(code.startswith("K80") or code.startswith("574")),"normalized_code":code}
def combine(s1,s2,rad_available=True,dis_available=True):
    if not rad_available and not dis_available: return {"S4":None,"availability_state":"UNAVAILABLE"}
    vals=[v for v,a in ((s1,rad_available),(s2,dis_available)) if a and v is not None]
    return {"S4":int(any(vals)) if vals else None,"availability_state":"OBSERVED" if len(vals)==2 else "PARTIAL_COVERAGE"}
def run_full_phenotype(radiology_text=None,discharge_text=None,raw_code=None):
    r=run_radiology_phenotype(radiology_text) if radiology_text is not None else None
    d=run_discharge_phenotype(discharge_text) if discharge_text is not None else None
    out=combine(None if r is None else int(r["doc_positive"]),None if d is None else int(d["doc_positive"]),r is not None,d is not None)
    out.update({"S1":None if r is None else int(r["doc_positive"]),"S2":None if d is None else int(d["doc_positive"]),"S3":run_icd_concept_set(raw_code)["S3"] if raw_code is not None else None,"phenotype_version":PHENOTYPE_VERSION})
    return out
def validate_input(x):
    for k in ("local_patient_id","local_encounter_id"):
        if not x.get(k): raise ValueError(f"Missing required field: {k}")
    return True
