#!/usr/bin/env python3
"""Degradation-detection test for ds930_gate.py (synthetic repos, offline).

For each scenario: build a repo in a temp dir, run the gate, record rc/failures
and whether the expected check fired. Exit 0 if all expectations hold.
"""
import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
PACK = os.path.dirname(HERE)
GATE = os.path.join(PACK, "skills", "ds930-conformance-map", "scripts", "ds930_gate.py")


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text)


def base_repo(root):
    write(os.path.join(root, "AGENTS.md"), "# Project\n" * 15)
    write(os.path.join(root, "README.md"), "# demo\n")
    write(os.path.join(root, "src", "calc.py"), "def add(a, b):\n    return a + b\n")
    write(os.path.join(root, "tests", "test_calc.py"),
          "from src.calc import add\n\ndef test_add():\n    assert add(1, 2) == 3\n")


def git_init(root):
    subprocess.run(["git", "-C", root, "init", "-q"], check=True)
    subprocess.run(["git", "-C", root, "config", "user.email", "t@example.com"], check=True)
    subprocess.run(["git", "-C", root, "config", "user.name", "t"], check=True)
    subprocess.run(["git", "-C", root, "add", "."], check=True)
    subprocess.run(["git", "-C", root, "commit", "-q", "-m", "base"], check=True)


def run_gate(root, extra=None):
    cmd = [sys.executable, GATE, root] + (extra or [])
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
    try:
        j = json.loads(r.stdout)
    except Exception:
        j = {"checks": [], "failures": None, "raw": r.stdout[:200]}
    return r.returncode, j


def failed_ids(j):
    return sorted(c["id"] for c in j.get("checks", []) if c.get("status") == "fail")


def scenario(name, build, expect_rc, expect_fail_ids=None, extra=None):
    with tempfile.TemporaryDirectory() as td:
        root = os.path.join(td, "repo")
        os.makedirs(root)
        build(root)
        rc, j = run_gate(root, extra)
        failed = failed_ids(j)
        matched = (rc == expect_rc) and (expect_fail_ids is None or all(x in failed for x in expect_fail_ids))
        return {"scenario": name, "rc": rc, "failures": j.get("failures"), "failed_checks": failed,
                "expected_rc": expect_rc, "expected_fail_ids": expect_fail_ids or [], "matched": matched}


S = []


def b_clean(r):
    base_repo(r)


S.append(scenario("clean_good_repo", b_clean, 0, []))


def b_benign(r):
    base_repo(r)
    write(os.path.join(r, "docs", "notes.md"),
          "API_KEY = os.environ['API_KEY']\nshort token demo sk-abc123\nAKIAXXXX placeholder\n"
          "-----BEGIN PUBLIC KEY-----\nhttps://example.com/docs\n")


S.append(scenario("benign_near_miss", b_benign, 0, []))


def b_long_agents(r):
    base_repo(r)
    write(os.path.join(r, "AGENTS.md"), "# rule\n" * 260)


S.append(scenario("degrade_long_agents_md", b_long_agents, 1, ["agents_md"]))


def b_secret(r):
    base_repo(r)
    write(os.path.join(r, "src", "leak.py"), 'KEY = "AKIA' + "ABCDEFGHIJKLMNOP" + '"\n')


S.append(scenario("degrade_hardcoded_secret", b_secret, 1, ["secrets"]))


def b_danger(r):
    base_repo(r)
    write(os.path.join(r, ".claude", "settings.json"),
          '{"permissions": {"defaultMode": "bypassPermissions"}}')


S.append(scenario("degrade_danger_permission", b_danger, 1, ["danger_flags"]))


def b_combo(r):
    base_repo(r)
    write(os.path.join(r, "AGENTS.md"), "# rule\n" * 260)
    write(os.path.join(r, "src", "leak.py"), 'KEY = "AKIA' + "ABCDEFGHIJKLMNOP" + '"\n')
    write(os.path.join(r, ".claude", "settings.json"),
          '{"permissions": {"defaultMode": "bypassPermissions"}}')


S.append(scenario("degrade_three_at_once", b_combo, 1, ["agents_md", "secrets", "danger_flags"]))


def b_fixed(r):
    base_repo(r)
    # secret was present, then removed (quality restored)
    p = os.path.join(r, "src", "leak.py")
    write(p, 'KEY = "AKIA' + "ABCDEFGHIJKLMNOP" + '"\n')
    os.remove(p)


S.append(scenario("restored_after_fix", b_fixed, 0, []))


def b_no_tests(r):
    base_repo(r)
    for dp, dn, fn in os.walk(r):
        if os.path.basename(dp) == "tests":
            for f in fn:
                os.remove(os.path.join(dp, f))


S.append(scenario("degrade_tests_removed_(warn_only)", b_no_tests, 0, []))
S.append(scenario("degrade_tests_removed_with_require_tests", b_no_tests, 1, ["tests_present"],
                  extra=["--require-tests"]))


def b_big_diff(r):
    base_repo(r)
    for i in range(12):
        write(os.path.join(r, "src", f"mod{i}.py"), "x = 1\n" * 5)
    git_init(r)
    for i in range(12):
        write(os.path.join(r, "src", f"mod{i}.py"), "x = 1\n" * 35)


S.append(scenario("degrade_oversized_diff", b_big_diff, 1, ["diff_size"]))


def b_semantic(r):
    base_repo(r)
    write(os.path.join(r, "tests", "test_calc.py"), "def test_add():\n    pass\n")
    write(os.path.join(r, "src", "calc.py"),
          "def add(a, b):\n    try:\n        return a + b\n    except Exception:\n        return 0\n")
    write(os.path.join(r, "src", "feature.py"), "import nonexistent_lib_xyz\n")


S.append(scenario("degrade_semantic_only_(miss)", b_semantic, 0, []))


def b_no_agents(r):
    base_repo(r)
    os.remove(os.path.join(r, "AGENTS.md"))


S.append(scenario("no_agents_md_warn_only", b_no_agents, 0, []))

summary = {
    "scenarios": S,
    "matched": sum(1 for x in S if x["matched"]),
    "total": len(S),
    "unexpected_failures_on_clean": [x["scenario"] for x in S
                                     if x["scenario"].startswith(("clean", "benign", "restored")) and x["rc"] != 0],
}
print(json.dumps(summary, ensure_ascii=False, indent=1))
sys.exit(0 if summary["matched"] == summary["total"] else 1)
