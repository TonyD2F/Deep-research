"""Fast in-process tests for the v3 enforcement layer.

Unlike the v2 CLI tests, these call the modules directly so the suite stays quick.
"""
import contextlib
import io
import json
import os
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import sources  # noqa: E402
import validate_report  # noqa: E402

GOOD = """# Test Report
**AS_OF:** 2026-10-17 · **Mode:** Quick

## Executive Summary
Solid-state batteries are entering limited pilot production in 2026 [1]. Independent testing reports energy density gains of roughly 30 percent over lithium-ion cells [2]. Cost remains the main barrier to mass adoption according to industry analysts [3].

## 1. Findings
Pilot lines exist at several manufacturers and shipments are small [1][2]. Costs are expected to fall as yields improve [3].
**Confidence:** Medium - two independent sources, one analyst estimate.

## Key Controversies
Some analysts argue timelines are optimistic [3] while manufacturers disagree [1].

## Limitations & Gaps
No primary financial filings were reviewed.

## Bibliography
[1] Org A. Pilot update. 2026-09-01. https://a.example.org/pilot
[2] Lab B. Test results. 2026-08-01. https://b.example.edu/results
[3] Analyst C. Cost outlook. 2026-07-01. https://c.example.com/cost
"""


def call(module, *args):
    old = sys.argv
    sys.argv = [module.__file__, *[str(x) for x in args]]
    out = io.StringIO()
    code = 0
    try:
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            module.main()
    except SystemExit as e:
        code = e.code if isinstance(e.code, int) else (0 if e.code is None else 1)
    finally:
        sys.argv = old
    return code, out.getvalue()


def add(d, url, typ="official", date="2026-09-01", anchor="phrase seen on page"):
    return call(sources, "add", "--dir", d, "--url", url, "--title", "T", "--type", typ,
                "--access", "public", "--date", date, "--fetched", "--anchor", anchor)


class V3(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.d = os.path.join(self.tmp.name, "w")
        call(sources, "init", "--dir", self.d, "--mode", "quick", "--as-of", "2026-10-17",
             "--topic", "general")
        for i, (u, t) in enumerate((
                ("https://a.example.org/pilot", "official"),
                ("https://b.example.edu/results", "academic"),
                ("https://c.example.com/cost", "secondary-industry"))):
            self.assertEqual(add(self.d, u, t)[0], 0)
        self.rep = os.path.join(self.tmp.name, "report.md")
        with open(self.rep, "w", encoding="utf-8") as f:
            f.write(GOOD)
        self.src = os.path.join(self.d, "sources.json")

    def tearDown(self):
        self.tmp.cleanup()

    def validate(self, *extra):
        return call(validate_report, self.rep, "--sources", self.src, "--mode", "quick",
                    "--min-words", "50", *extra)

    def runfile(self):
        with open(os.path.join(self.d, "run.json"), encoding="utf-8") as f:
            return json.load(f)

    # manifest, budget, query log
    def test_manifest_created_with_budget_and_topic(self):
        r = self.runfile()
        self.assertEqual(r["topic"], "general")
        self.assertEqual(r["budget"], {"searches": 6, "reads": 3})
        self.assertEqual(r["counts"]["reads"], 3)

    def test_mode_budgets(self):
        for mode, expected in (("lite", (10, 5)), ("standard", (20, 12)),
                               ("deep", (35, 22)), ("ultradeep", (60, 35))):
            d = os.path.join(self.tmp.name, mode)
            call(sources, "init", "--dir", d, "--mode", mode, "--as-of", "2026-11-26")
            with open(os.path.join(d, "run.json"), encoding="utf-8") as f:
                r = json.load(f)
            self.assertEqual((r["budget"]["searches"], r["budget"]["reads"]), expected)

    def test_query_dedupe_and_budget(self):
        self.assertEqual(call(sources, "query", "--dir", self.d, "--text", "battery pilot lines 2026",
                              "--angle", "official")[0], 0)
        rc, out = call(sources, "query", "--dir", self.d, "--text", "battery pilot lines 2026")
        self.assertEqual(rc, 2)
        self.assertIn("exact repeat", out)
        rc, out = call(sources, "query", "--dir", self.d, "--text", "battery pilot lines 2026 update")
        self.assertEqual(rc, 0)
        self.assertIn("near-duplicate", out)

    def test_query_cap_enforced(self):
        d = os.path.join(self.tmp.name, "cap")
        call(sources, "init", "--dir", d, "--mode", "quick", "--as-of", "2026-11-26",
             "--searches", "1")
        self.assertEqual(call(sources, "query", "--dir", d, "--text", "first query")[0], 0)
        rc, out = call(sources, "query", "--dir", d, "--text", "second query")
        self.assertEqual(rc, 2)
        self.assertIn("exhausted", out)
        self.assertEqual(call(sources, "budget", "--dir", d)[0], 0)

    def test_read_budget_command_fails_when_over(self):
        d = os.path.join(self.tmp.name, "rb")
        call(sources, "init", "--dir", d, "--mode", "quick", "--as-of", "2026-11-26", "--reads", "1")
        add(d, "https://one.example.org/a")
        add(d, "https://two.example.org/b")
        rc, out = call(sources, "budget", "--dir", d)
        self.assertEqual(rc, 1)
        self.assertIn("BUDGET EXCEEDED", out)

    # anchors and snapshots
    def test_snapshot_verified_and_tamper_detected(self):
        snap = os.path.join(self.tmp.name, "page.txt")
        with open(snap, "w", encoding="utf-8") as f:
            f.write("A long article. The pilot line opened in 2026 with tiny shipments.")
        rc, out = call(sources, "read", "--dir", self.d, "--id", "1",
                       "--anchor", "pilot line opened in 2026", "--snapshot", snap)
        self.assertEqual(rc, 0, out)
        self.assertIn("snapshot verified", out)
        self.assertEqual(call(sources, "verify-anchors", "--dir", self.d)[0], 0)
        with open(snap, "a", encoding="utf-8") as f:
            f.write("\nchanged after reading")
        rc, out = call(sources, "verify-anchors", "--dir", self.d)
        self.assertEqual(rc, 1)
        self.assertIn("snapshot changed", out)

    def test_anchor_not_in_snapshot_refused(self):
        snap = os.path.join(self.tmp.name, "other.txt")
        with open(snap, "w", encoding="utf-8") as f:
            f.write("Nothing about batteries here.")
        rc, out = call(sources, "read", "--dir", self.d, "--id", "2",
                       "--anchor", "pilot line opened", "--snapshot", snap)
        self.assertEqual(rc, 2)
        self.assertIn("anchor not found", out)

    def test_tampered_anchor_fails_validator(self):
        with open(self.src, encoding="utf-8") as f:
            reg = json.load(f)
        reg["sources"][0]["anchor"] = "a totally different phrase"
        with open(self.src, "w", encoding="utf-8") as f:
            json.dump(reg, f)
        rc, out = self.validate()
        self.assertEqual(rc, 1)
        self.assertIn("anchor changed", out)

    # conflicts, strict mode, json, freshness, tiers
    def test_conflict_must_be_disclosed_under_strict(self):
        for q in ("query one", "query two"):
            self.assertEqual(call(sources, "query", "--dir", self.d, "--text", q)[0], 0)
        rc, out = call(sources, "conflict", "--dir", self.d, "--claim", "timelines hold",
                       "--counter", "timelines slip", "--ids", "1,3")
        self.assertEqual(rc, 0, out)
        rc, out = self.validate()
        self.assertEqual(rc, 0, out)
        rc, out = self.validate("--strict")
        self.assertEqual(rc, 1)
        self.assertIn("open conflict", out)
        with open(self.rep, encoding="utf-8") as f:
            txt = f.read()
        txt = txt.replace("## Bibliography", "## Conflicts\nTimelines slip [3] versus hold [1]; unresolved.\n\n## Bibliography")
        with open(self.rep, "w", encoding="utf-8") as f:
            f.write(txt)
        rc, out = self.validate("--strict")
        self.assertEqual(rc, 0, out)

    def test_strict_requires_query_log(self):
        rc, _ = self.validate("--strict")
        self.assertEqual(rc, 1)
        for q in ("first angle", "second angle"):
            call(sources, "query", "--dir", self.d, "--text", q)
        rc, out = self.validate("--strict")
        self.assertEqual(rc, 0, out)

    def test_json_output(self):
        rc, out = self.validate("--json")
        self.assertEqual(rc, 0, out)
        payload = json.loads(out)
        self.assertTrue(payload["pass"])
        self.assertIn("words", payload["stats"])

    def test_stale_sources_fail_under_strict(self):
        with open(self.src, encoding="utf-8") as f:
            reg = json.load(f)
        for s in reg["sources"]:
            s["date"] = "2024-01-01"
        with open(self.src, "w", encoding="utf-8") as f:
            json.dump(reg, f)
        with open(os.path.join(self.d, "run.json"), encoding="utf-8") as f:
            run = json.load(f)
        run["topic"] = "ai"
        with open(os.path.join(self.d, "run.json"), "w", encoding="utf-8") as f:
            json.dump(run, f)
        rc, out = call(sources, "stats", "--dir", self.d)
        self.assertEqual(rc, 0, out)
        self.assertIn("stale", out)
        rc, out = self.validate("--strict")
        self.assertEqual(rc, 1)
        self.assertIn("stale", out)

    def test_low_tier_share_strict_fails(self):
        for i in range(5):
            add(self.d, "https://reddit.example.org/thread%d" % i, "community")
        rc, out = call(sources, "stats", "--dir", self.d, "--strict")
        self.assertEqual(rc, 1)
        self.assertIn("community/low-tier", out)

    def test_handoff_packet(self):
        rc, out = call(sources, "handoff", "--dir", self.d, "--question", "Should we build it?",
                       "--report", self.rep, "--open-question", "What does it cost?")
        self.assertEqual(rc, 0, out)
        with open(os.path.join(self.d, "handoff.json"), encoding="utf-8") as f:
            h = json.load(f)
        self.assertEqual(h["question"], "Should we build it?")
        self.assertEqual(h["open_questions"], ["What does it cost?"])
        self.assertEqual(h["sources"]["approved"], 3)


if __name__ == "__main__":
    unittest.main(verbosity=2)
