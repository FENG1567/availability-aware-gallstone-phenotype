"""label_functions.py - stage5 weak-supervision label functions (version R1).
USAGE LIMIT: weak labels decide candidate generation / sampling priority ONLY.
They are NOT reference labels and never override the reference standard."""
import re

def lf_has_entity(text):
    return bool(re.search(r"gallstone|cholelith|choledocholith|hepatolith|calculus|biliary sludge", text, re.I))

def lf_explicit_negative(text):
    return bool(re.search(r"no (evidence of )?(gallstone|cholelith|choledocholith|stone)", text, re.I))

def lf_history_only(text):
    return bool(re.search(r"(history of|h/o|pmh).{0,40}(gallstone|cholelith)", text, re.I))

def lf_family(text):
    return bool(re.search(r"family history.{0,40}(gallstone|cholelith)", text, re.I))

def lf_postop(text):
    return bool(re.search(r"(status post|s/p|post).{0,20}cholecystectomy", text, re.I))

def lf_resolved(text):
    return bool(re.search(r"(removed|extracted|retrieved|passed|cleared).{0,30}(stone|calculus)", text, re.I))

def lf_excluded_entity(text):
    return bool(re.search(r"(renal|kidney|ureteral|bladder|pancreatic|salivary).{0,20}(stone|calculus)|appendicolith|fecalith", text, re.I))

def lf_copy_forward(text):
    return bool(re.search(r"copy forward|copied from|ct fwd", text, re.I))
