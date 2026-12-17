#!/usr/bin/env python3
import json, sys, os
here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
p = sys.argv[1] if len(sys.argv) > 1 else os.path.join(here, "references", "registry.json")
r = json.load(open(p, encoding="utf-8"))
errs = []
ids = [a["id"] for a in r["aps"]]
if len(ids) != len(set(ids)): errs.append("duplicate AP id")
tk = set(r["triggers"]); dk = set(r["diverters"])
for a in r["aps"]:
    for t in a.get("triggers", []):
        if t not in tk: errs.append(f"{a['id']}: unknown trigger {t}")
    for d in a.get("diverters", []):
        if d not in dk: errs.append(f"{a['id']}: unknown diverter {d}")
    if a.get("status") not in ("candidate", "trial", "promoted", "retired"):
        errs.append(f"{a['id']}: bad status")
print(json.dumps({"version": r.get("version"), "aps": len(r["aps"]), "triggers": len(tk), "errors": errs}, ensure_ascii=False))
sys.exit(1 if errs else 0)
