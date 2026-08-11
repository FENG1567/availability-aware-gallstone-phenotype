"""Normalize ICD codes: strip dots/spaces, uppercase. Provide tests."""
import csv
import json
import re
import sys
from pathlib import Path

def norm(code):
    """Standardize an ICD code: remove dots and spaces, uppercase, keep alnum."""
    c = re.sub(r"[^A-Za-z0-9]", "", str(code)).upper()
    return c

def test_normalization():
    cases = [
        ("574.0", "5740"),
        ("57400", "57400"),
        ("k80.00", "K8000"),
        ("K80-00", "K8000"),
        (" K80.9 ", "K809"),
        ("0FT44ZZ", "0FT44ZZ"),
        ("51.23", "5123"),
        ("51 23", "5123"),
    ]
    for raw, expect in cases:
        got = norm(raw)
        assert got == expect, f"norm({raw!r})={got!r} expected {expect!r}"
    print("normalization tests: PASS (%d cases)" % len(cases))

def test_icd_set_integrity(rows):
    errors = []
    seen = set()
    for r in rows:
        key = (r["icd_version"], norm(r["icd_code_standardized"]))
        if key in seen:
            errors.append("duplicate " + str(key))
        seen.add(key)
        if not re.fullmatch(r"[A-Z0-9]+", norm(r["icd_code_standardized"])):
            errors.append("bad chars " + r["icd_code_standardized"])
        if not r["title"].strip():
            errors.append("empty title " + r["icd_code_standardized"])
    icd9 = [norm(r["icd_code_standardized"]) for r in rows if r["icd_version"] == "9"]
    icd10 = [norm(r["icd_code_standardized"]) for r in rows if r["icd_version"] == "10"]
    for c in icd9:
        if not c.startswith("574"):
            errors.append("ICD9 outside 574*: " + c)
    for c in icd10:
        if not c.startswith("K80"):
            errors.append("ICD10 outside K80*: " + c)
    if errors:
        print("FAIL:", errors)
        sys.exit(1)
    print("icd set integrity: PASS (%d ICD9, %d ICD10)" % (len(icd9), len(icd10)))

def test_anchor_set_integrity(rows):
    errors = []
    seen = set()
    for r in rows:
        key = (r["system"], norm(r["standardized"]))
        if key in seen:
            errors.append("duplicate " + str(key))
        seen.add(key)
    if errors:
        print("FAIL:", errors)
        sys.exit(1)
    print("anchor set integrity: PASS (%d anchors)" % len(rows))

if __name__ == "__main__":
    test_normalization()
    config_dir = Path(__file__).resolve().parent
    icd_path = Path(sys.argv[1]) if len(sys.argv) > 1 else config_dir / "icd_concept_sets.csv"
    anchor_path = Path(sys.argv[2]) if len(sys.argv) > 2 else config_dir / "procedure_anchors.csv"
    with icd_path.open(encoding="utf-8") as fh:
        icd_rows = list(csv.DictReader(l for l in fh if l.strip() and not l.startswith("#")))
    test_icd_set_integrity(icd_rows)
    with anchor_path.open(encoding="utf-8") as fh:
        anchor_rows = list(csv.DictReader(l for l in fh if l.strip() and not l.startswith("#")))
    test_anchor_set_integrity(anchor_rows)
    if len(sys.argv) > 3:
        with open(sys.argv[3], "w", encoding="utf-8") as fh:
            json.dump({"norm_rule": "strip non-alnum, uppercase", "tested": True}, fh, indent=1)
        print("wrote", sys.argv[3])
