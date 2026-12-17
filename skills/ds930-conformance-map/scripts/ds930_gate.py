#!/usr/bin/env python3
"""ds930_gate.py - deterministic screening subset for DS-930-style reviews.

Usage: python3 ds930_gate.py <repo_or_dir> [--max-agents-lines 200]
                             [--max-files 10] [--max-lines 300]

Checks (all deterministic, no network, stdlib only):
  - AGENTS.md exists at root and is shorter than --max-agents-lines
  - no obvious secret patterns in text files (small deny-list)
  - test files/directories exist
  - dangerous agent permission flags appear in config files
  - uncommitted diff size (git repos only) within thresholds

Exit 0 = no failures (warnings may still be present), 1 = failures.
Output: one JSON object on stdout.
"""
import json
import os
import re
import subprocess
import sys

TEXT_EXT = {".md", ".txt", ".py", ".js", ".ts", ".json", ".yml", ".yaml",
            ".toml", ".ini", ".sh", ".ps1", ".cfg", ".env", ""}
SECRET_PATTERNS = {
    "aws_key": re.compile(r"AKIA[0-9A-Z]{16}"),
    "private_key": re.compile(r"-----BEGIN (RSA |EC |OPENSSH )?PRIVATE KEY-----"),
    "github_token": re.compile(r"gh[pousr]_[A-Za-z0-9]{20,}"),
    "openai_like": re.compile(r"\bsk-[A-Za-z0-9]{20,}"),
    "slack_token": re.compile(r"xox[baprs]-[A-Za-z0-9-]{10,}"),
}
DANGER_FLAGS = [
    ("bypassPermissions", re.compile(r"bypassPermissions")),
    ("danger-full-access", re.compile(r"danger-full-access")),
    ("disable_bypass_mode_off", re.compile(r"disableBypassPermissionsMode\s*[\"']?\s*:\s*[\"']?disable")),
]


def walk_files(root):
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames
                       if d not in (".git", "__pycache__", "node_modules", ".venv", "venv", "dist", "build")]
        for fn in filenames:
            yield os.path.join(dirpath, fn)


def check_agents_md(root, max_lines):
    p = os.path.join(root, "AGENTS.md")
    if not os.path.exists(p):
        return {"id": "agents_md", "status": "warn", "detail": "AGENTS.md not found"},
    n = sum(1 for _ in open(p, encoding="utf-8", errors="replace"))
    if n >= max_lines:
        return {"id": "agents_md", "status": "fail", "detail": f"AGENTS.md has {n} lines (limit {max_lines})"}
    return {"id": "agents_md", "status": "pass", "detail": f"{n} lines"}


def check_secrets(root):
    findings = []
    for p in walk_files(root):
        if os.path.splitext(p)[1].lower() not in TEXT_EXT:
            continue
        try:
            if os.path.getsize(p) > 2_000_000:
                continue
            with open(p, encoding="utf-8", errors="ignore") as fh:
                for i, line in enumerate(fh, 1):
                    for name, rx in SECRET_PATTERNS.items():
                        if rx.search(line):
                            findings.append({"file": os.path.relpath(p, root), "line": i, "pattern": name})
        except OSError:
            continue
    return {"id": "secrets", "status": "fail" if findings else "pass",
            "detail": findings[:20], "count": len(findings)}


def check_tests(root):
    found = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in (".git", "__pycache__", "node_modules", ".venv", "venv")]
        for fn in filenames:
            low = fn.lower()
            if low.startswith("test_") or low.endswith("_test.py") or ".test." in low or low.startswith("test."):
                found.append(os.path.relpath(os.path.join(dirpath, fn), root))
    return {"id": "tests_present", "status": "pass" if found else "warn",
            "detail": found[:10], "count": len(found)}


def check_danger_flags(root):
    hits = []
    for p in walk_files(root):
        b = os.path.basename(p).lower()
        if not (b.endswith(".json") or b.endswith(".yaml") or b.endswith(".yml") or "settings" in b):
            continue
        try:
            text = open(p, encoding="utf-8", errors="ignore").read(1_000_000)
        except OSError:
            continue
        for name, rx in DANGER_FLAGS:
            if rx.search(text) and name != "disable_bypass_mode_off":
                hits.append({"file": os.path.relpath(p, root), "flag": name})
    return {"id": "danger_flags", "status": "fail" if hits else "pass", "detail": hits[:20]}


def check_git_diff(root, max_files, max_lines):
    if not os.path.isdir(os.path.join(root, ".git")):
        return {"id": "diff_size", "status": "skip", "detail": "not a git repository"}
    try:
        out = subprocess.run(["git", "-C", root, "diff", "--numstat", "HEAD"],
                             capture_output=True, text=True, timeout=20)
        if out.returncode != 0:
            return {"id": "diff_size", "status": "warn", "detail": "git diff failed"}
        files = lines = 0
        for row in out.stdout.strip().splitlines():
            parts = row.split("\t")
            if len(parts) >= 2 and parts[0].isdigit() and parts[1].isdigit():
                files += 1
                lines += int(parts[0]) + int(parts[1])
        status = "fail" if (files > max_files or lines > max_lines) else "pass"
        return {"id": "diff_size", "status": status,
                "detail": {"files": files, "lines": lines, "limits": [max_files, max_lines]}}
    except Exception as e:
        return {"id": "diff_size", "status": "warn", "detail": str(e)}


def main():
    if len(sys.argv) < 2:
        print("usage: ds930_gate.py <repo_or_dir> [--require-tests] [--max-agents-lines 200] [--max-files 10] [--max-lines 300]", file=sys.stderr)
        return 2
    root = os.path.abspath(sys.argv[1])
    args = sys.argv[2:]
    opt = {"max_agents_lines": 200, "max_files": 10, "max_lines": 300, "require_tests": False}
    i = 0
    while i < len(args):
        a = args[i]
        if a == "--require-tests":
            opt["require_tests"] = True
            i += 1
            continue
        key = a.lstrip("-").replace("-", "_")
        if key in opt and i + 1 < len(args):
            try:
                opt[key] = int(args[i + 1])
            except ValueError:
                pass
            i += 2
            continue
        i += 1
    checks = [
        check_agents_md(root, opt["max_agents_lines"]),
        check_secrets(root),
        check_tests(root),
        check_danger_flags(root),
        check_git_diff(root, opt["max_files"], opt["max_lines"]),
    ]
    if opt["require_tests"]:
        for c in checks:
            if c["id"] == "tests_present" and c["status"] == "warn":
                c["status"] = "fail"
                c["detail"] = "no test files found (--require-tests)"
    fails = sum(1 for c in checks if c["status"] == "fail")
    print(json.dumps({"root": os.path.basename(root), "checks": checks, "failures": fails},
                     ensure_ascii=False, indent=1))
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
