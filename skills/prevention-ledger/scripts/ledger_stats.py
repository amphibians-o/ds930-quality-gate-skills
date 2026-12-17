#!/usr/bin/env python3
"""Per-AP stats from a ledger JSONL (append-only) with honest 'unmeasured' handling.

Usage: ledger_stats.py <ledger.jsonl> [registry.json]
"""
import collections, json, os, sys
here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
led = sys.argv[1]
reg = json.load(open(sys.argv[2] if len(sys.argv) > 2 else os.path.join(here, "references", "registry.json"), encoding="utf-8"))
rows = [json.loads(l) for l in open(led, encoding="utf-8") if l.strip()]
by = collections.defaultdict(lambda: {"hits": 0, "diverted": 0, "no_incident": 0, "open": 0, "resolved": 0, "recurred": 0})
for r in rows:
    a = by[r.get("id")]
    a["hits"] += 1
    st = r.get("status")
    if st in ("diverted", "no_incident", "open"): a[st] += 1
    oc = r.get("outcome")
    if oc in ("resolved", "recurred"): a[oc] += 1
out = {}
for k, v in sorted(by.items()):
    measured = v["hits"] > 0 and (v["resolved"] + v["recurred"]) > 0
    out[k] = {**v, "outcome_measured": measured, "note": "" if measured else "outcome未記録のため r 推定不能"}
print(json.dumps(out, ensure_ascii=False, indent=1))
