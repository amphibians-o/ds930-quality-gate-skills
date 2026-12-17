#!/usr/bin/env python3
"""Mechanical trigger scan over fixtures or a registry-parameterized override.

Usage: trigger_scan.py [registry.json] [fixtures.json] [override.json]
"""
import json, os, re, sys
here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
reg_p = sys.argv[1] if len(sys.argv) > 1 else os.path.join(here, "references", "registry.json")
fix_p = sys.argv[2] if len(sys.argv) > 2 else os.path.join(here, "references", "fixtures.json")
over = json.loads(open(sys.argv[3], encoding="utf-8").read()) if len(sys.argv) > 3 else {}
reg = json.load(open(reg_p, encoding="utf-8"))
fx = json.load(open(fix_p, encoding="utf-8"))
for tid, ov in over.items():
    if tid in reg["triggers"]:
        reg["triggers"][tid]["params"].update(ov)

def pats(tid):
    p = reg["triggers"][tid]["params"]
    if "patterns" in p: return p["patterns"]
    if "phrases" in p: return [re.escape(x) for x in p["phrases"]]
    return []

def scan(text):
    hits = []
    for tid, t in reg["triggers"].items():
        if t["kind"] != "regex_any": continue
        for rx in pats(tid):
            if re.search(rx, text):
                hits.append(tid); break
    return hits

res = {}; tp = fp = 0
pos = [x for x in fx if x["label"] == "positive"]
ctl = [x for x in fx if x["label"] == "control"]
for it in fx:
    h = scan(it["text"]); res[it["id"]] = h
    if it["label"] == "positive" and h: tp += 1
    if it["label"] == "control" and h: fp += 1
print(json.dumps({"positive_flagged": f"{tp}/{len(pos)}", "control_false_pos": f"{fp}/{len(ctl)}", "hits": res}, ensure_ascii=False))
