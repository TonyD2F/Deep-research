#!/usr/bin/env python3
"""Mechanical gate for research-to-planning handoffs.

Usage: check_plan.py plan.md [--spec spec.md] [--research report.md] [--json] [--strict]

Checks that a plan is actually actionable: an evidence trail, a real decision with
alternatives, pass/fail acceptance checks, and a verification command per task.
Exit 0 = pass, 1 = fail, 2 = usage error. Stdlib only.
"""
import argparse
import json
import os
import re
import sys

VERSION = "1.0.0"
HEAD = re.compile(r"^#{1,4}\s+(.+?)\s*$", re.M)
PLACEHOLDER = re.compile(r"\b(TODO|TBD|FIXME|XXX)\b", re.I)
TASK = re.compile(r"^\s*(?:[-*]\s+\[[ xX]\]|[-*]\s+\*\*Task|\d+[.)]\s+)", re.M)
EVIDENCE_MARK = re.compile(r"\[\d+\]|https?://|handoff\.json|report\.md|\bsource\b", re.I)
CHECK_MARK = re.compile(r"`|exit\s+0|\bPASS\b|\btest\b|\bscreenshot\b|\bplaywright\b|\bcurl\b", re.I)

ALIASES = {
    "goal": ("goal", "problem", "objective"),
    "evidence": ("evidence", "sources", "findings"),
    "options": ("options", "alternatives", "approaches"),
    "acceptance": ("acceptance", "acceptance checks", "done"),
    "tasks": ("tasks", "implementation", "steps"),
    "risks": ("risks", "risk"),
    "rollback": ("rollback", "revert", "recovery"),
    "scope": ("out of scope", "non-goals", "backlog"),
}


def sections(text):
    marks = list(HEAD.finditer(text))
    out = {}
    for i, m in enumerate(marks):
        end = marks[i + 1].start() if i + 1 < len(marks) else len(text)
        title = m.group(1).strip().lower()
        out.setdefault(title, "")
        out[title] += text[m.end():end]
    return out


def find(secs, key):
    for title, body in secs.items():
        for alias in ALIASES[key]:
            if alias in title or title in alias:
                return body
    return ""


def task_blocks(body):
    lines = body.splitlines()
    starts = [i for i, line in enumerate(lines) if TASK.match(line)]
    blocks = []
    for j, start in enumerate(starts):
        end = starts[j + 1] if j + 1 < len(starts) else len(lines)
        blocks.append("\n".join(lines[start:end]))
    return blocks


def check(plan_path, spec_path=None, research_path=None, strict=False):
    fails, warns = [], []
    if not os.path.exists(plan_path):
        return {"pass": False, "fails": ["plan not found: %s" % plan_path], "warns": [], "stats": {}}
    with open(plan_path, encoding="utf-8") as f:
        text = f.read()
    secs = sections(text)
    stats = {"sections": sorted(secs), "tasks": 0, "acceptance_checks": 0}

    if PLACEHOLDER.search(text):
        fails.append("placeholder text in plan (TODO/TBD/FIXME/XXX)")

    got = {key: bool(find(secs, key).strip()) for key in ALIASES}
    for key in ("goal", "evidence", "options", "acceptance", "tasks", "risks", "rollback", "scope"):
        if not got[key]:
            fails.append("missing section: %s" % key)

    evidence = find(secs, "evidence")
    if evidence.strip() and not EVIDENCE_MARK.search(evidence):
        fails.append("Evidence section has no sources, [n] citations, or handoff/report pointer")

    options = find(secs, "options")
    if options.strip():
        rows = [ln for ln in options.splitlines()
                if ln.strip().startswith(("-", "*", "|"))
                and not re.match(r"^\s*\|[\s|:-]+\|\s*$", ln)
                and not re.match(r"^\s*\|?\s*(option|what|cost|evidence)", ln, re.I)]
        if len(rows) < 2:
            fails.append("Options section lists fewer than two real options")
        elif not EVIDENCE_MARK.search(options):
            fails.append("Options section has no evidence links")

    acc = find(secs, "acceptance")
    checks = [ln for ln in acc.splitlines() if ln.strip().startswith(("-", "*", "1.", "2.", "3.")) or CHECK_MARK.search(ln)]
    stats["acceptance_checks"] = len(checks)
    if acc.strip() and not checks:
        fails.append("Acceptance section has no pass/fail checks")
    elif checks and not any(CHECK_MARK.search(ln) for ln in checks):
        fails.append("Acceptance checks are not pass/fail commands or rendered screens")

    tasks = find(secs, "tasks")
    blocks = task_blocks(tasks)
    stats["tasks"] = len(blocks)
    if tasks.strip() and not blocks:
        fails.append("Tasks section has no task items")
    for i, block in enumerate(blocks, 1):
        low = block.lower()
        if "verify:" not in low:
            fails.append("task %d has no Verify: command" % i)
        if "files:" not in low:
            warns.append("task %d has no Files: list" % i)
        if not re.search(r"\S", block.split("\n", 1)[-1]):
            fails.append("task %d has no objective" % i)

    if "provenance" not in secs and "assumptions" not in secs:
        warns.append("no Provenance/Assumptions section recording skillchain and judgement calls")

    if spec_path:
        if not os.path.exists(spec_path):
            fails.append("spec not found: %s" % spec_path)
        else:
            with open(spec_path, encoding="utf-8") as f:
                ssecs = sections(f.read())
            for key in ("goal", "acceptance", "scope"):
                if not find(ssecs, key).strip():
                    fails.append("spec missing section: %s" % key)

    if research_path:
        if not os.path.exists(research_path):
            fails.append("research report not found: %s" % research_path)
        else:
            with open(research_path, encoding="utf-8") as f:
                report = f.read()
            if not report.strip():
                fails.append("research report is empty")
            if not EVIDENCE_MARK.search(evidence) and "[" in report:
                warns.append("plan evidence section does not point into the research report")

    if strict and warns:
        fails.extend(warns)
        warns = []

    return {"pass": not fails, "fails": fails, "warns": warns, "stats": stats}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("plan")
    ap.add_argument("--spec")
    ap.add_argument("--research")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--strict", action="store_true")
    ap.add_argument("--version", action="version", version="%(prog)s " + VERSION)
    a = ap.parse_args()
    result = check(a.plan, a.spec, a.research, a.strict)
    if a.json:
        print(json.dumps(result, indent=2))
    else:
        print("tasks=%d acceptance_checks=%d" % (
            result.get("stats", {}).get("tasks", 0),
            result.get("stats", {}).get("acceptance_checks", 0)))
        for w in result["warns"]:
            print("WARN: " + w)
        for f in result["fails"]:
            print("FAIL: " + f)
        print("PASS" if result["pass"] else "FAILED")
    sys.exit(0 if result["pass"] else 1)


if __name__ == "__main__":
    main()
