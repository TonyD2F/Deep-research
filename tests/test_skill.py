import json, os, subprocess, sys, tempfile, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "scripts", "sources.py")
VAL = os.path.join(ROOT, "scripts", "validate_report.py")


def run(*args):
    p = subprocess.run([sys.executable, *args], capture_output=True, text=True)
    return p.returncode, p.stdout + p.stderr


def add(d, url, typ="official", **kw):
    return run(SRC, "add", "--dir", d, "--url", url, "--title", kw.get("title", "T"), "--type", typ,
               "--access", kw.get("access", "public"), "--date", kw.get("date", "2026-09-01"),
               *(["--fetched", "--anchor", "phrase seen on page"] if kw.get("fetched", True) else []))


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


class T(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.d = os.path.join(self.tmp.name, "w")
        run(SRC, "init", "--dir", self.d, "--mode", "quick", "--as-of", "2026-10-17")
        add(self.d, "https://a.example.org/pilot")
        add(self.d, "https://b.example.edu/results", "academic")
        add(self.d, "https://c.example.com/cost", "secondary-industry")
        self.rep = os.path.join(self.tmp.name, "r.md")

    def tearDown(self):
        self.tmp.cleanup()

    def validate(self, text, *extra):
        with open(self.rep, "w") as fh:
            fh.write(text)
        return run(VAL, self.rep, "--sources", os.path.join(self.d, "sources.json"), "--mode", "quick",
                   "--min-words", "50", *extra)

    # registry
    def test_dedupe_normalizes(self):
        rc, out = add(self.d, "https://www.a.example.org/pilot/")
        self.assertIn("duplicate", out)
        with open(os.path.join(self.d, "sources.json")) as fh:
            reg = json.load(fh)
        self.assertEqual(len(reg["sources"]), 3)

    def test_bad_inputs(self):
        self.assertEqual(add(self.d, "ftp://x.org/a")[0], 2)
        self.assertEqual(add(self.d, "https://x.org/new", date="yesterday")[0], 2)
        self.assertEqual(add(self.d, "https://x.org/new", typ="blog")[0], 2)

    def test_circular_rejected(self):
        rc, out = add(self.d, "https://registrar.example.com/mine", access="private-user-owned")
        self.assertIn("REJECTED", out)
        with open(os.path.join(self.d, "sources.json")) as fh:
            reg = json.load(fh)
        self.assertEqual(len(reg["dropped"]), 1)

    def test_stats_quick_passes_standard_fails(self):
        self.assertEqual(run(SRC, "stats", "--dir", self.d)[0], 0)
        rc, out = run(SRC, "stats", "--dir", self.d, "--mode", "standard")
        self.assertEqual(rc, 1)
        self.assertIn("GATES FAILED", out)

    def test_domain_concentration_fails(self):
        d2 = os.path.join(self.tmp.name, "c")
        run(SRC, "init", "--dir", d2, "--mode", "standard", "--as-of", "2026-10-17")
        for i in range(13):
            add(d2, "https://same.example.com/p%d" % i)
        rc, out = run(SRC, "stats", "--dir", d2)
        self.assertEqual(rc, 1)
        self.assertIn("share", out)

    def test_authority_guess(self):
        sys.path.insert(0, os.path.join(ROOT, "scripts"))
        import sources
        self.assertEqual(sources.authority_guess("https://www.cdc.gov/x"), 9)
        self.assertEqual(sources.authority_guess("https://www.reddit.com/r/x"), 3)
        self.assertEqual(sources.authority_guess("https://www.reuters.com/a"), 7)

    # validator
    def test_good_passes(self):
        rc, out = self.validate(GOOD)
        self.assertEqual(rc, 0, out)

    def test_missing_bib_entry_fails(self):
        rc, out = self.validate(GOOD.replace("[3] Analyst C. Cost outlook. 2026-07-01. https://c.example.com/cost\n", ""))
        self.assertEqual(rc, 1)
        self.assertIn("cited but not in bibliography", out)

    def test_dropped_source_fails(self):
        run(SRC, "drop", "--dir", self.d, "--id", "3", "--reason", "weak")
        rc, out = self.validate(GOOD)
        self.assertEqual(rc, 1)
        self.assertIn("dropped sources resurrected", out)

    def test_placeholder_fails(self):
        rc, out = self.validate(GOOD.replace("Limitations & Gaps\nNo primary", "Limitations & Gaps\nTODO fill. No primary"))
        self.assertEqual(rc, 1)
        self.assertIn("placeholder", out)

    def test_url_mismatch_fails(self):
        rc, out = self.validate(GOOD.replace("https://c.example.com/cost", "https://evil.example.com/cost"))
        self.assertEqual(rc, 1)
        self.assertIn("differs from registry", out)

    def test_missing_sections_fail(self):
        rc, out = self.validate(GOOD.replace("## Limitations & Gaps\nNo primary financial filings were reviewed.\n", ""), "--mode", "standard")
        self.assertEqual(rc, 1)

    def test_uncited_numbers_fail(self):
        bad = GOOD.replace("[1][2]. Costs", ". Costs")
        bad += "\n"
        txt = bad.replace("## Key Controversies", "Revenue grew 40 percent in 2025 across all regions worldwide.\nMargins reached 22 percent in the latest quarter reported.\nShipments hit 5000 units during the pilot phase overall.\n\n## Key Controversies")
        rc, out = self.validate(txt, "--mode", "standard")
        self.assertEqual(rc, 1)
        self.assertIn("lack a citation", out)

    def test_range_citation(self):
        rc, out = self.validate(GOOD.replace("[1][2]", "[1-2]"))
        self.assertEqual(rc, 0, out)

    # v2: evidence model
    def test_unread_source_fails_unless_allowed(self):
        add(self.d, "https://d.example.org/snip", fetched=False)
        txt = GOOD.replace("[3] Analyst C", "[4] Snip D. x. 2026. https://d.example.org/snip\n[3] Analyst C").replace("barrier to mass adoption according to industry analysts [3]", "barrier to mass adoption according to industry analysts [3][4]")
        rc, out = self.validate(txt)
        self.assertEqual(rc, 1)
        self.assertIn("never read", out)
        rc, out = self.validate(txt, "--allow-unfetched")
        self.assertEqual(rc, 0, out)
        self.assertIn("WARN", out)

    def test_fabricated_claim_on_unread_source_now_fails(self):
        d2 = os.path.join(self.tmp.name, "f")
        run(SRC, "init", "--dir", d2, "--mode", "quick", "--as-of", "2026-11-19")
        add(d2, "https://example.com/a", fetched=False)
        add(d2, "https://example.org/b", fetched=False)
        with open(self.rep, "w") as fh:
            fh.write("# R\nAS_OF 2026-11-19. Summary: The widget market grew 340 percent in 2025 per sources [1].\nConfidence: High. Limitations and gaps: none. Counter controversies: none.\nRevenue hit 9.2 billion dollars in the year overall [2].\n## References\n[1] https://example.com/a\n[2] https://example.org/b\n")
        rc, out = run(VAL, self.rep, "--sources", os.path.join(d2, "sources.json"), "--mode", "quick", "--min-words", "10")
        self.assertEqual(rc, 1, out)

    def test_anchor_limits(self):
        rc, _ = run(SRC, "fetched", "--dir", self.d, "--id", "1", "--anchor", " ".join(["w"] * 16))
        self.assertEqual(rc, 2)
        rc, _ = run(SRC, "fetched", "--dir", self.d, "--id", "1", "--anchor", "short phrase")
        self.assertEqual(rc, 0)

    def test_claim_needs_read_source(self):
        add(self.d, "https://u.example.org/unread", fetched=False)
        rc, out = run(SRC, "claim", "--dir", self.d, "--text", "x", "--ids", "4", "--verdict", "supported", "--anchor", "a b")
        self.assertEqual(rc, 2)
        self.assertIn("never read", out)

    def test_claim_ledger_enforced_in_lite(self):
        rc, out = self.validate(GOOD, "--mode", "lite")
        self.assertEqual(rc, 1)
        self.assertIn("verified claims", out)
        for i in (1, 2, 3):
            self.assertEqual(run(SRC, "claim", "--dir", self.d, "--text", "claim %d" % i, "--ids", str(i), "--verdict", "supported", "--anchor", "seen it")[0], 0)
        rc, out = self.validate(GOOD, "--mode", "lite")
        self.assertEqual(rc, 0, out)

    def test_unsupported_claim_left_in_report_fails(self):
        run(SRC, "claim", "--dir", self.d, "--text", "Solid-state batteries are entering limited pilot production in 2026", "--ids", "1", "--verdict", "unsupported")
        rc, out = self.validate(GOOD)
        self.assertEqual(rc, 1)
        self.assertIn("judged unsupported", out)

    def test_lite_gates(self):
        add(self.d, "https://d.example.net/1"); add(self.d, "https://e.example.net/2")
        self.assertEqual(run(SRC, "stats", "--dir", self.d, "--mode", "lite")[0], 0)

    def test_fetched_share_gate(self):
        d2 = os.path.join(self.tmp.name, "g")
        run(SRC, "init", "--dir", d2, "--mode", "quick", "--as-of", "2026-11-19")
        for i in range(3):
            add(d2, "https://s%d.example.org/x" % i, fetched=False)
        rc, out = run(SRC, "stats", "--dir", d2)
        self.assertEqual(rc, 1)
        self.assertIn("read (fetched) share", out)

    def test_empty_report(self):
        rc, out = self.validate("")
        self.assertEqual(rc, 1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
