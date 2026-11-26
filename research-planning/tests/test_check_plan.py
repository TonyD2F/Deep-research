"""Tests for research-planning/scripts/check_plan.py (in-process, fast)."""
import contextlib
import io
import json
import os
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import check_plan  # noqa: E402

VALID = """# Plan: Add a widget

## Goal
Ship the widget behind a flag.

## Evidence
Report: `research/widget_2026-11-26/report.md`. Finding: latency fell 20 percent [1].

## Options
| Option | Buys | Cost | Evidence |
|---|---|---|---|
| A (chosen) | speed | complexity | [1] |
| B (rejected) | simplicity | slower | [2] |

## Tasks
1. Add the module.
   Files: `src/widget.py`
   Depends on: none
   Verify: `python -m unittest test_widget` exits 0
   Evidence: [1]

2. Wire the flag.
   Files: `src/app.py`
   Depends on: 1
   Verify: rendered page shows the widget at 390px
   Evidence: [1]

## Acceptance
- [ ] `python -m unittest test_widget` exits 0
- [ ] Screenshot at 390px shows no overflow

## Risks
| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| regression | low | medium | flag |

## Rollback
Remove the feature flag and revert `src/app.py`.

## Out of scope
Mobile SDK.

## Provenance
Skills used: ultimate-deep-research, writing-plans.
"""


def call(*args):
    old = sys.argv
    sys.argv = [check_plan.__file__, *[str(x) for x in args]]
    out = io.StringIO()
    code = 0
    try:
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            check_plan.main()
    except SystemExit as e:
        code = e.code if isinstance(e.code, int) else (0 if e.code is None else 1)
    finally:
        sys.argv = old
    return code, out.getvalue()


class PlanGate(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.plan = os.path.join(self.tmp.name, "plan.md")
        with open(self.plan, "w", encoding="utf-8") as f:
            f.write(VALID)

    def tearDown(self):
        self.tmp.cleanup()

    def test_valid_plan_passes(self):
        rc, out = call(self.plan)
        self.assertEqual(rc, 0, out)

    def test_task_without_verify_fails(self):
        txt = VALID.replace("   Verify: `python -m unittest test_widget` exits 0\n", "")
        with open(self.plan, "w", encoding="utf-8") as f:
            f.write(txt)
        rc, out = call(self.plan)
        self.assertEqual(rc, 1)
        self.assertIn("no Verify: command", out)

    def test_placeholder_fails(self):
        with open(self.plan, "w", encoding="utf-8") as f:
            f.write(VALID.replace("Ship the widget behind a flag.", "TODO ship the widget."))
        rc, out = call(self.plan)
        self.assertEqual(rc, 1)
        self.assertIn("placeholder", out)

    def test_missing_sections_fail(self):
        with open(self.plan, "w", encoding="utf-8") as f:
            f.write("# Plan\n\n## Goal\nDo it.\n")
        rc, out = call(self.plan)
        self.assertEqual(rc, 1)
        self.assertIn("missing section: evidence", out)

    def test_single_option_fails(self):
        txt = VALID.replace("| B (rejected) | simplicity | slower | [2] |\n", "")
        with open(self.plan, "w", encoding="utf-8") as f:
            f.write(txt)
        rc, out = call(self.plan)
        self.assertEqual(rc, 1)
        self.assertIn("fewer than two", out)

    def test_acceptance_must_be_pass_fail(self):
        txt = VALID.replace("- [ ] `python -m unittest test_widget` exits 0", "- [ ] It works nicely")
        txt = txt.replace("- [ ] Screenshot at 390px shows no overflow", "- [ ] Looks good")
        with open(self.plan, "w", encoding="utf-8") as f:
            f.write(txt)
        rc, out = call(self.plan)
        self.assertEqual(rc, 1)

    def test_strict_fails_on_missing_files(self):
        txt = VALID.replace("   Files: `src/widget.py`\n", "")
        with open(self.plan, "w", encoding="utf-8") as f:
            f.write(txt)
        self.assertEqual(call(self.plan)[0], 0)
        rc, out = call(self.plan, "--strict")
        self.assertEqual(rc, 1)
        self.assertIn("no Files: list", out)

    def test_json_output(self):
        rc, out = call(self.plan, "--json")
        self.assertEqual(rc, 0, out)
        payload = json.loads(out)
        self.assertTrue(payload["pass"])
        self.assertEqual(payload["stats"]["tasks"], 2)

    def test_missing_research_report_fails(self):
        rc, out = call(self.plan, "--research", os.path.join(self.tmp.name, "missing.md"))
        self.assertEqual(rc, 1)
        self.assertIn("research report not found", out)

    def test_spec_cross_check(self):
        spec = os.path.join(self.tmp.name, "spec.md")
        with open(spec, "w", encoding="utf-8") as f:
            f.write("# Spec\n\n## Goal\nWidget.\n\n## Acceptance\n`command` exits 0\n\n## Non-goals\nSDK.\n")
        rc, out = call(self.plan, "--spec", spec)
        self.assertEqual(rc, 0, out)
        with open(spec, "w", encoding="utf-8") as f:
            f.write("# Spec\n\n## Goal\nWidget.\n")
        rc, out = call(self.plan, "--spec", spec)
        self.assertEqual(rc, 1)
        self.assertIn("spec missing section: acceptance", out)


if __name__ == "__main__":
    unittest.main(verbosity=2)
