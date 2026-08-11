#!/usr/bin/env python3
import json,pathlib,sys
root=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/"phenotype"))
from phenotype_api import combine,validate_input
rows=[json.loads(x) for x in (root/"synthetic_data"/"synthetic_cases.jsonl").read_text(encoding="utf-8").splitlines()]
assert len(rows)==12
for r in rows: validate_input(r)
assert combine(0,0,False,False)["S4"] is None
assert combine(1,0,True,True)["S4"]==1
print("PUBLIC_SMOKE_PASS",len(rows))
