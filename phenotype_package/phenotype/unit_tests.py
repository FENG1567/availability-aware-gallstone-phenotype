"""unit_tests.py - stage5 rule engine unit tests (run: python3 unit_tests.py)"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from rules_engine import classify_document

CASES = [
    ("No gallstones are seen.", "radiology", (False, True)),
    ("Multiple gallstones are present within the gallbladder.", "radiology", (True, False)),
    ("Status post cholecystectomy. No residual stones.", "radiology", (False, True)),
    ("History of cholelithiasis.", "radiology", (False, False)),
    ("Common bile duct stone with dilation.", "radiology", (True, False)),
    ("Rule out choledocholithiasis.", "radiology", (False, False)),
    ("Renal stone in the left kidney.", "radiology", (False, False)),
    ("Biliary sludge within the gallbladder.", "radiology", (True, False)),
    ("Family history of gallstones.", "radiology", (False, False)),
    ("Acute cholecystitis without evidence of gallstones.", "radiology", (False, True)),
    ("Stone extraction performed via ERCP.", "radiology", (True, False)),
    ("Bladder stone seen on cystogram.", "radiology", (False, False)),
    ("Gallstones versus sludge.", "radiology", (False, False)),
    ("Patient with known gallstones, no change.", "radiology", (True, False)),
]

def run():
    fails = 0
    for sent, ntype, exp in CASES:
        r = classify_document(sent, ntype)
        got = (r["doc_positive"], r["doc_negative"])
        if got != exp:
            fails += 1
            print(f"FAIL: {sent!r} got {got} exp {exp}")
    print(f"unit tests: {len(CASES) - fails}/{len(CASES)} passed")
    return fails

if __name__ == "__main__":
    sys.exit(1 if run() else 0)
