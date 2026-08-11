#!/usr/bin/env python3
"""Stage 5c: S1 radiology + S2 discharge rule engine (frozen rules, version R1).
Layer aggregation: sentence -> section -> document -> patient (index admission window).
Outputs per-hit evidence with rule IDs."""
import re
import csv
import sys
import json
import os
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

RULES_VERSION = "R1"

# ---------- build term patterns from dictionary ----------
def load_dictionary(path):
    pats = {"ENTITY": [], "ANATOMY": [], "NEG": [], "HIST": [], "FAM": [], "COND": [],
            "COMP": [], "POSTOP": [], "RESOLVED": [], "COPYFWD": [], "EXCL": []}
    with open(path, encoding="utf-8-sig") as fh:
        for r in csv.DictReader(fh):
            cat = r["category"]
            group = "ENTITY" if cat.startswith("ENTITY") else ("ANATOMY" if cat.startswith("ANATOMY") else cat)
            if group not in pats:
                continue
            toks = [r["term"]] + ([v.strip() for v in r["variants"].split(",") if v.strip()] if r["variants"] else [])
            for t in toks:
                pats[group].append(t)
    compiled = {}
    for g, toks in pats.items():
        # escape regex specials; '?' in COND is literal question mark
        esc = [re.escape(t) for t in toks]
        compiled[g] = re.compile(r"\b(" + "|".join(esc) + r")\b", re.IGNORECASE)
    return compiled

DICT_PATH = str(Path(__file__).with_name("dictionary.csv"))
PATS = load_dictionary(DICT_PATH)

# ---------- section detection ----------
S1_SECTIONS = {
    "IMPRESSION": re.compile(r"^\s*IMPRESSION\s*:?", re.IGNORECASE),
    "FINDINGS": re.compile(r"^\s*FINDINGS\s*:?", re.IGNORECASE),
    "INDICATION": re.compile(r"^\s*INDICATION\s*:?", re.IGNORECASE),
    "TECHNIQUE": re.compile(r"^\s*TECHNIQUE\s*:?", re.IGNORECASE),
    "COMPARISON": re.compile(r"^\s*COMPARISON\s*:?", re.IGNORECASE),
}
S2_SECTIONS = {
    "DIAGNOSIS": re.compile(r"^\s*(DISCHARGE\s+)?DIAGNOS(IS|ES)\s*:?", re.IGNORECASE),
    "HOSPITAL_COURSE": re.compile(r"^\s*HOSPITAL\s+COURSE\s*:?", re.IGNORECASE),
    "PROBLEM_LIST": re.compile(r"^\s*PROBLEM\s+LIST\s*:?", re.IGNORECASE),
    "PAST_MEDICAL": re.compile(r"^\s*PAST\s+MEDICAL\s+HISTORY\s*:?", re.IGNORECASE),
    "CHIEF_COMPLAINT": re.compile(r"^\s*CHIEF\s+COMPLAINT\s*:?", re.IGNORECASE),
    "HISTORY_PRESENT": re.compile(r"^\s*HISTORY\s+OF\s+PRESENTING\s+ILLNESS\s*:?", re.IGNORECASE),
    "MEDICATIONS": re.compile(r"^\s*MEDICATIONS?\s*:?", re.IGNORECASE),
    "DISCHARGE_INSTRUCTIONS": re.compile(r"^\s*DISCHARGE\s+INSTRUCTIONS?\s*:?", re.IGNORECASE),
}

def split_sentences(text):
    text = re.sub(r"\s+", " ", text)
    parts = re.split(r"(?<=[.;:!?])\s+(?=[A-Z])", text)
    return [p.strip() for p in parts if p.strip()]

def detect_sections(text, sections_map):
    """Return list of (section_name, body_text) - simple header-based split."""
    lines = text.split("\n")
    cur = "BODY"
    sections = []
    for ln in lines:
        matched = None
        for name, pat in sections_map.items():
            if pat.match(ln):
                matched = name
                break
        if matched:
            cur = matched
            sections.append([matched, ln])
        else:
            if sections and sections[-1][0] == cur:
                sections[-1][1] += " " + ln
            else:
                sections.append([cur, ln])
    return sections

def context_flags(sentence):
    """Return dict of context flags from sentence."""
    flags = {"neg": False, "hist": False, "fam": False, "cond": False, "comp": False,
             "postop": False, "resolved": False, "copyfwd": False, "excl": []}
    # R1.NEG-EXC: 'no change'/'no interval change'/'unchanged' is comparison context, not negation of stone
    if not re.search(r"no (interval )?change|unchanged|stable", sentence, re.IGNORECASE):
        for m in PATS["NEG"].finditer(sentence):
            flags["neg"] = True
    if PATS["HIST"].search(sentence):
        flags["hist"] = True
    if PATS["FAM"].search(sentence):
        flags["fam"] = True
    if PATS["COND"].search(sentence):
        flags["cond"] = True
    if PATS["COMP"].search(sentence):
        flags["comp"] = True
    if PATS["POSTOP"].search(sentence):
        flags["postop"] = True
    if PATS["RESOLVED"].search(sentence):
        flags["resolved"] = True
    if PATS["COPYFWD"].search(sentence):
        flags["copyfwd"] = True
    for m in PATS["EXCL"].finditer(sentence):
        flags["excl"].append(m.group(0))
    return flags

def entity_hits(sentence):
    """Return list of entity hits with span offsets."""
    hits = []
    for m in PATS["ENTITY"].finditer(sentence):
        hits.append({"text": m.group(0), "start": m.start(), "end": m.end(), "rule": "DICT_ENTITY"})
    return hits

def is_exclusion_context(sentence, hit_start, hit_end):
    """Check if entity hit is within an exclusion expression (e.g., 'renal stone')."""
    # window around hit
    lo = max(0, hit_start - 12)
    hi = min(len(sentence), hit_end + 12)
    window = sentence[lo:hi]
    for m in PATS["EXCL"].finditer(window):
        # exclusion term overlapping or adjacent to entity
        if m.start() <= hit_end and m.end() >= hit_start - 4:
            return True, m.group(0)
    # anatomy check: stone in pancreas/ureter etc is covered by EXCL patterns
    return False, None

def classify_document(text, note_type):
    """Run rules on one document; return doc-level signal + hit list."""
    sections_map = S1_SECTIONS if note_type == "radiology" else S2_SECTIONS
    sections = detect_sections(text, sections_map)
    doc_hits = []
    doc_positive = False
    doc_negative_stone = False
    doc_only_history = True
    doc_only_postop = False
    saw_any_stone_signal = False
    saw_positive = False
    saw_negative = False

    for sec_name, sec_text in sections:
        for sent in split_sentences(sec_text):
            hits = entity_hits(sent)
            if not hits:
                continue
            flags = context_flags(sent)
            for h in hits:
                excl, excl_term = is_exclusion_context(sent, h["start"], h["end"])
                hit = {
                    "section": sec_name,
                    "sentence": sent,
                    "start": h["start"],
                    "end": h["end"],
                    "text": h["text"],
                    "flags": {k: v for k, v in flags.items() if k != "excl"},
                    "excluded": excl,
                    "excluded_term": excl_term,
                    "rules": [f"R1.{note_type[:3]}.ENTITY"],
                    "version": RULES_VERSION,
                }
                # rule chain
                if excl:
                    hit["rules"].append("R1.EXCL")
                    hit["verdict"] = "excluded"
                    doc_hits.append(hit)
                    continue
                if flags["fam"]:
                    hit["rules"].append("R1.FAM")
                    hit["verdict"] = "family"
                    doc_hits.append(hit)
                    continue
                if flags["hist"] and not flags["neg"] and not flags["cond"]:
                    hit["rules"].append("R1.HIST")
                    hit["verdict"] = "history"
                    doc_hits.append(hit)
                    continue
                if flags["neg"]:
                    hit["rules"].append("R1.NEG")
                    hit["verdict"] = "negative"
                    saw_negative = True
                    doc_hits.append(hit)
                    continue
                if flags["cond"]:
                    hit["rules"].append("R1.COND")
                    hit["verdict"] = "conditional"
                    doc_hits.append(hit)
                    continue
                # positive path
                if flags["resolved"]:
                    hit["rules"].append("R1.RESOLVED")
                if flags["postop"]:
                    hit["rules"].append("R1.POSTOP")
                hit["verdict"] = "positive"
                hit["rules"].append("R1.POS")
                saw_positive = True
                saw_any_stone_signal = True
                doc_hits.append(hit)

    # doc-level aggregation
    if saw_positive:
        doc_positive = True
    if saw_negative and not saw_positive:
        doc_negative_stone = True
    return {
        "doc_positive": doc_positive,
        "doc_negative": doc_negative_stone,
        "hits": doc_hits,
        "n_positive_hits": sum(1 for h in doc_hits if h["verdict"] == "positive"),
        "n_history_hits": sum(1 for h in doc_hits if h["verdict"] == "history"),
        "n_negative_hits": sum(1 for h in doc_hits if h["verdict"] == "negative"),
        "copyfwd": any(h["flags"].get("copyfwd") for h in doc_hits),
    }

if __name__ == "__main__":
    # quick self-test on synthetic sentences
    tests = [
        ("No gallstones are seen.", "radiology", False, True),
        ("Multiple gallstones are present within the gallbladder.", "radiology", True, False),
        ("Status post cholecystectomy. No residual stones.", "radiology", False, True),
        ("History of cholelithiasis.", "radiology", False, False),
        ("Common bile duct stone with dilation.", "radiology", True, False),
        ("Rule out choledocholithiasis.", "radiology", False, False),
        ("Renal stone in the left kidney.", "radiology", False, False),
        ("Biliary sludge within the gallbladder.", "radiology", True, False),
        ("Family history of gallstones.", "radiology", False, False),
        ("Acute cholecystitis without evidence of gallstones.", "radiology", False, True),
        ("Stone extraction performed via ERCP.", "radiology", True, False),
    ]
    ok = 0
    for sent, ntype, exp_pos, exp_neg in tests:
        r = classify_document(sent, ntype)
        got_pos, got_neg = r["doc_positive"], r["doc_negative"]
        passed = (got_pos == exp_pos) and (got_neg == exp_neg)
        ok += passed
        print(f"{'PASS' if passed else 'FAIL'}: {sent!r} -> pos={got_pos} neg={got_neg} (exp {exp_pos}/{exp_neg})")
    print(f"self-test: {ok}/{len(tests)}")
