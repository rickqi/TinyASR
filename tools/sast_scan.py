#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 TinyASR Android contributors
"""Run the pinned, offline-semgrep SAST scan in report-only mode.

The scanner uses the repository-local rules in tools/sast_rules.yml with
semgrep==1.190.0.  It reads app/src/main/java and tools, writes the raw JSON and
a short text summary under --out (default build/sast), and never changes source
files.  Findings are reported but do not fail the command; an unavailable tool,
version mismatch, semgrep error or unreadable result does.

Usage:
  python tools/sast_scan.py
  python tools/sast_scan.py --out build/sast --semgrep semgrep
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys

PINNED_SEMGREP = "1.190.0"
RULES_REL = os.path.join("tools", "sast_rules.yml")
TARGETS = ("app/src/main/java", "tools")


def semgrep_version(semgrep, root):
    result = subprocess.run([semgrep, "--version"], cwd=root, text=True, capture_output=True, timeout=60)
    if result.returncode != 0:
        raise RuntimeError("cannot run semgrep --version: %s" % (result.stderr or result.stdout).strip()[:500])
    text = (result.stdout or result.stderr).strip()
    match = re.search(r"\b(\d+\.\d+\.\d+)\b", text)
    if not match:
        raise RuntimeError("unrecognised semgrep version output: %r" % text[:200])
    return text, match.group(1)


def count_rules(path):
    count = 0
    with open(path, "r", encoding="utf-8") as handle:
        for line in handle:
            if re.match(r"^\s*-\s+id:\s*", line):
                count += 1
    return count


def write_summary(out_dir, version, rules_path, rules_count, results, targets):
    summary_path = os.path.join(out_dir, "sast-summary.txt")
    lines = [
        "TinyASR SAST report (report-only)",
        "semgrep: %s" % version,
        "rules: %s (%d rules)" % (rules_path, rules_count),
        "targets: %s" % ", ".join(targets),
        "findings: %d" % len(results),
        "",
    ]
    ordered = sorted(results, key=lambda item: (
        item.get("path", ""),
        int((item.get("start") or {}).get("line") or 0),
        item.get("check_id", ""),
    ))
    for item in ordered:
        extra = item.get("extra") or {}
        start = item.get("start") or {}
        message = str(extra.get("message") or "").strip().splitlines()
        message = message[0][:260] if message else ""
        lines.append("- [%s] %s %s:%s: %s" % (
            extra.get("severity", "UNKNOWN"),
            item.get("check_id", "unknown-rule"),
            item.get("path", "unknown-path"),
            start.get("line", "?"),
            message,
        ))
    if not ordered:
        lines.append("- no findings")
    lines.extend([
        "",
        "Report-only: findings do not fail this script. Review intentional findings",
        "(for example the bundled WebView JavaScript bridge) and fix real issues;",
        "do not add a baseline that hides new findings.",
    ])
    with open(summary_path, "w", encoding="utf-8", newline="\n") as handle:
        handle.write("\n".join(lines) + "\n")
    return summary_path


def run_scan(root, out_dir, semgrep, rules, allow_version_mismatch=False):
    if not os.path.isfile(rules):
        raise RuntimeError("SAST rules file not found: %s" % rules)
    version_text, version = semgrep_version(semgrep, root)
    if version != PINNED_SEMGREP and not allow_version_mismatch:
        raise RuntimeError("semgrep version is %s, expected %s (install semgrep==%s)" % (
            version, PINNED_SEMGREP, PINNED_SEMGREP))
    rules_count = count_rules(rules)
    if rules_count == 0:
        raise RuntimeError("no rules found in %s" % rules)
    os.makedirs(out_dir, exist_ok=True)
    command = [
        semgrep, "scan",
        "--config", rules,
        "--metrics=off",
        "--disable-version-check",
        "--no-git-ignore",
        "--quiet",
        "--json",
        *TARGETS,
    ]
    env = os.environ.copy()
    env["SEMGREP_SEND_METRICS"] = "off"
    result = subprocess.run(command, cwd=root, env=env, text=True, capture_output=True, timeout=600)
    with open(os.path.join(out_dir, "semgrep.json"), "w", encoding="utf-8", newline="\n") as handle:
        handle.write(result.stdout or "")
    with open(os.path.join(out_dir, "semgrep.stderr.log"), "w", encoding="utf-8", newline="\n") as handle:
        handle.write(result.stderr or "")
    try:
        payload = json.loads(result.stdout or "")
    except Exception as exc:
        detail = (result.stderr or result.stdout or "").strip()[-500:]
        raise RuntimeError("semgrep did not return readable JSON (exit %d): %s; %s" % (
            result.returncode, exc, detail))
    if not isinstance(payload, dict) or not isinstance(payload.get("results"), list):
        raise RuntimeError("semgrep JSON has unexpected shape")
    tool_errors = payload.get("errors") or []
    if tool_errors:
        first = tool_errors[0]
        detail = first.get("message", "") if isinstance(first, dict) else str(first)
        raise RuntimeError("semgrep reported %d scan error(s): %s" % (len(tool_errors), str(detail)[:400]))
    results = payload["results"]
    summary = write_summary(out_dir, version_text, rules, rules_count, results, TARGETS)
    print("SAST_REPORT_ONLY semgrep=%s rules=%d findings=%d report=%s" % (
        version, rules_count, len(results), summary))
    for line in open(summary, "r", encoding="utf-8"):
        if line.startswith("- ["):
            print(line.rstrip())
    return 0


def main(argv=None):
    root_default = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    parser = argparse.ArgumentParser(description="Run TinyASR's report-only Semgrep SAST scan.")
    parser.add_argument("--root", default=root_default, help="repository root (default: %(default)s)")
    parser.add_argument("--out", default=None, help="report directory (default: <root>/build/sast)")
    parser.add_argument("--semgrep", default=None, help="semgrep executable (default: discover on PATH)")
    parser.add_argument("--rules", default=None, help="rules file (default: <root>/tools/sast_rules.yml)")
    parser.add_argument("--allow-version-mismatch", action="store_true",
                        help="allow a semgrep version other than the pinned %s" % PINNED_SEMGREP)
    args = parser.parse_args(argv)
    root = os.path.abspath(args.root)
    out_dir = os.path.abspath(args.out) if args.out else os.path.join(root, "build", "sast")
    rules = os.path.abspath(args.rules) if args.rules else os.path.join(root, RULES_REL)
    semgrep = args.semgrep or shutil.which("semgrep")
    if not semgrep:
        print("[sast] ERROR semgrep not found; install semgrep==%s or pass --semgrep" % PINNED_SEMGREP,
              file=sys.stderr)
        return 2
    try:
        return run_scan(root, out_dir, semgrep, rules, args.allow_version_mismatch)
    except Exception as exc:
        print("[sast] ERROR %s" % exc, file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
