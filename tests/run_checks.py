#!/usr/bin/env python3
"""Self-checks for the ds930-prevention skill pack (offline, stdlib only).

Run: python3 tests/run_checks.py
Exit 0 = all pass.
"""
import json
import os
import re
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKILLS = os.path.join(ROOT, "skills")
MAP = os.path.join(SKILLS, "ds930-conformance-map")
PL = os.path.join(SKILLS, "prevention-ledger")

errors = []
report = {}

# 1. frontmatter of both skills
fm = {}
for name, d in (("ds930-conformance-map", MAP), ("prevention-ledger", PL)):
    p = os.path.join(d, "SKILL.md")
    txt = open(p, encoding="utf-8").read()
    if not txt.startswith("---\n"):
        errors.append(f"{name}: missing frontmatter")
        continue
    block = txt.split("---", 2)[1]
    nm = re.search(r"^name:\s*(.+)$", block, re.M)
    ds = re.search(r"^description:\s*(.+)$", block, re.M)
    if not nm or nm.group(1).strip().strip('"') != name:
        errors.append(f"{name}: name mismatch")
    desc = ds.group(1).strip().strip('"') if ds else ""
    if not desc or len(desc) > 60:
        errors.append(f"{name}: description missing or >60 chars ({len(desc)})")
    fm[name] = {"description_len": len(desc)}
report["frontmatter"] = fm


def run(cmd, cwd=None):
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=60)
    return r.returncode, r.stdout, r.stderr


# 2. registry integrity
rc, out, err = run([sys.executable, os.path.join(PL, "scripts", "registry_check.py")])
try:
    reg = json.loads(out)
except Exception:
    reg = {"raw": out[:200], "err": err[:200]}
report["registry"] = reg
if rc != 0 or reg.get("errors"):
    errors.append("registry_check failed")

# 3. trigger scan baseline on fixtures
rc, out, err = run([sys.executable, os.path.join(PL, "scripts", "trigger_scan.py")])
try:
    ts = json.loads(out)
except Exception:
    ts = {"raw": out[:200], "err": err[:200]}
report["trigger_scan"] = {"positive_flagged": ts.get("positive_flagged"), "control_false_pos": ts.get("control_false_pos")}
tp = int(str(ts.get("positive_flagged", "0/0")).split("/")[0])
if tp < 5:
    errors.append(f"trigger_scan positives too low: {tp}")

# 4. ledger_stats on sample
rc, out, err = run([sys.executable, os.path.join(PL, "scripts", "ledger_stats.py"),
                    os.path.join(ROOT, "tests", "sample_ledger.jsonl")])
try:
    ls = json.loads(out)
except Exception:
    ls = {"raw": out[:200], "err": err[:200]}
report["ledger_stats"] = {k: {"hits": v["hits"], "outcome_measured": v["outcome_measured"]} for k, v in ls.items()}
if rc != 0:
    errors.append("ledger_stats failed")

# 5. ds930_gate self-test on synthetic repos (temp dirs)
gate = os.path.join(MAP, "scripts", "ds930_gate.py")
with tempfile.TemporaryDirectory() as td:
    good = os.path.join(td, "good")
    os.makedirs(os.path.join(good, "tests"))
    open(os.path.join(good, "AGENTS.md"), "w", encoding="utf-8").write("# repo\n" * 10)
    open(os.path.join(good, "tests", "test_a.py"), "w", encoding="utf-8").write("def test_a():\n    assert 1 == 1\n")
    rcg, outg, _ = run([sys.executable, gate, good])
    bad = os.path.join(td, "bad")
    os.makedirs(bad)
    open(os.path.join(bad, "AGENTS.md"), "w", encoding="utf-8").write("# repo\n" * 260)
    open(os.path.join(bad, "settings.json"), "w", encoding="utf-8").write('{"permissions": {"defaultMode": "bypassPermissions"}}')
    open(os.path.join(bad, "leak.txt"), "w", encoding="utf-8").write("AKIA" + "ABCDEFGHIJKLMNOP\n")
    rcb, outb, _ = run([sys.executable, gate, bad])
    jg = json.loads(outg) if outg.strip().startswith("{") else {}
    jb = json.loads(outb) if outb.strip().startswith("{") else {}
    report["gate_selftest"] = {"good_rc": rcg, "good_failures": jg.get("failures"),
                               "bad_rc": rcb, "bad_failures": jb.get("failures")}
    if rcg != 0 or jg.get("failures") != 0:
        errors.append("gate self-test (good repo) failed")
    if rcb != 1 or (jb.get("failures") or 0) < 2:
        errors.append("gate self-test (bad repo) failed")

# 6. release sanitization scan (no local paths / identifiers)
DENY = [re.compile(r"(?<![A-Za-z])[A-Za-z]:[\\/]"), re.compile(r"100\.125\."), re.compile(r"G55546"),
        re.compile(r"324si"), re.compile(r"tail115430")]
hits = []
for dp, dns, fns in os.walk(ROOT):
    dns[:] = [d for d in dns if d not in (".git", "__pycache__")]
    for fn in fns:
        if fn == "run_checks.py" or fn.endswith(".pyc"):
            continue
        p = os.path.join(dp, fn)
        try:
            text = open(p, encoding="utf-8", errors="ignore").read()
        except OSError:
            continue
        for rx in DENY:
            if rx.search(text):
                hits.append(os.path.relpath(p, ROOT))
                break
report["sanitization_hits"] = hits
if hits:
    errors.append(f"sanitization hits: {hits}")

report["errors"] = errors
print(json.dumps(report, ensure_ascii=False, indent=1))
sys.exit(1 if errors else 0)
