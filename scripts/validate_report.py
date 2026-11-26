#!/usr/bin/env python3
"""Validate a research report against its citation registry and run manifest.

Usage: validate_report.py report.md [--sources sources.json] [--mode standard]
       [--strict] [--json]

Exit 0 = pass (warnings allowed), 1 = fail, 2 = usage error. Stdlib only.

Default checks (all modes): structure, placeholders, citations, bibliography,
registry cross-check, claim ledger, uncited-number tolerance, anchor hashes.

--strict additionally enforces the v3 run manifest: search budget, minimum query
log, open-conflict disclosure, stale-source share, community/low-tier share.
The skill instructs P7 to run with --strict.
"""
import argparse
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
try:
    import sources as ev
except Exception:  # pragma: no cover - standalone fallback
    ev = None

VERSION = "3.0.0"

# Floors only catch empty/stub reports. Length is NOT a quality target (padding is an anti-pattern).
MIN_WORDS = {"quick": 60, "lite": 200, "standard": 300, "deep": 600, "ultradeep": 1000}
# Key claims that must be verified against a read source (claims.json) before delivery.
MIN_CLAIMS = {"quick": 0, "lite": 3, "standard": 6, "deep": 10, "ultradeep": 15}
MIN_QUERIES = {"quick": 2, "lite": 4, "standard": 8, "deep": 12, "ultradeep": 18}
HALF_LIFE = {"ai": 180, "software": 365, "security": 180, "crypto": 120, "markets": 180,
             "finance": 365, "law": 730, "medicine": 1095, "science": 1825, "hardware": 365,
             "general": 540}
MAX_UNCITED_NUMERIC = 0.10
MAX_UNVERIFIED_NUMERIC = 0.20
MAX_STALE_SHARE = 0.30
MAX_LOW_TIER_SHARE = 0.40
PLACEHOLDER = re.compile(r"\b(TODO|TBD|FIXME|XXX|lorem ipsum)\b|\[citation needed\]|\[\.\.\.\]|<[A-Z][A-Za-z ]{2,}[^>]*>", re.I)
HEAD_BIB = re.compile(r"^#{1,3}\s*(bibliography|references|sources)\b", re.I | re.M)
CITE = re.compile(r"\[(\d+(?:\s*[,\u2013\-]\s*\d+)*)\](?!\()")
BIB_LINE = re.compile(r"^\s*(?:[-*]\s*)?\[(\d+)\]\s*(.+)$")
URL = re.compile(r"https?://[^\s)>\]]+")


def expand(token):
    ids = set()
    for part in re.split(r"\s*,\s*", token):
        m = re.match(r"^(\d+)\s*[\u2013\-]\s*(\d+)$", part)
        if m:
            lo, hi = int(m.group(1)), int(m.group(2))
            if hi - lo > 50 or hi < lo:
                continue
            ids.update(range(lo, hi + 1))
        elif part.isdigit():
            ids.add(int(part))
    return ids


def norm(u):
    return u.rstrip("/.,;").lower().replace("://www.", "://").split("#")[0]


def norm_text(s):
    return " ".join((s or "").lower().split())


def hash_anchor(anchor):
    import hashlib
    return hashlib.sha256(norm_text(anchor).encode("utf-8")).hexdigest()


def hash_file(p):
    import hashlib
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def source_tier(s):
    if ev:
        return ev.tier_of(s)
    return s.get("tier", "quality")


def source_stale(s, as_of, half):
    if s.get("foundational"):
        return False
    if ev:
        d = ev.parse_date(s.get("date", "n.d."))
    else:
        d = None
    if not d or not as_of:
        return False
    return (as_of - d).days > half


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("report")
    ap.add_argument("--sources")
    ap.add_argument("--mode", default="standard", choices=list(MIN_WORDS))
    ap.add_argument("--min-words", type=int)
    ap.add_argument("--min-claims", type=int, help="override minimum verified claims")
    ap.add_argument("--strict", action="store_true",
                    help="enforce the v3 run manifest: budget, query log, conflicts, freshness, tiers")
    ap.add_argument("--json", action="store_true", help="machine-readable result")
    ap.add_argument("--allow-unfetched", action="store_true",
                    help="SCAN-only/degraded runs: cited snippet-only sources become warnings (state it in Limitations)")
    ap.add_argument("--version", action="version", version="%(prog)s " + VERSION)
    a = ap.parse_args()
    try:
        with open(a.report, encoding="utf-8") as f:
            text = f.read()
    except OSError as e:
        print("ERROR: %s" % e, file=sys.stderr); sys.exit(2)

    fails, warns = [], []
    stats = {}
    if not text.strip():
        result = {"pass": False, "fails": ["empty report"], "warns": []}
        print(json.dumps(result, indent=2) if a.json else "FAIL: empty report")
        sys.exit(1)

    m = None
    for m in HEAD_BIB.finditer(text):
        pass  # last matching heading = bibliography
    body, bib = (text[:m.start()], text[m.end():]) if m else (text, "")
    if not m:
        fails.append("no Bibliography/References section")

    body_nc = re.sub(r"```.*?```", "", body, flags=re.S)

    for pm in PLACEHOLDER.finditer(text):
        fails.append("placeholder text: %r" % pm.group(0)[:40])
        break

    low = body_nc.lower()
    if a.mode != "quick":
        if "executive summary" not in low and "summary" not in low:
            fails.append("missing Executive Summary")
        if "limitation" not in low and "gaps" not in low:
            fails.append("missing Limitations & Gaps section")
        if "controvers" not in low and "counter" not in low:
            fails.append("missing Key Controversies / Counter-evidence section")
        if "confidence" not in low:
            fails.append("no Confidence markers")
        if "as_of" not in low and "as of" not in low:
            warns.append("AS_OF date not stated")

    words = len(re.findall(r"\w+", body_nc))
    need = a.min_words if a.min_words is not None else MIN_WORDS[a.mode]
    if words < need:
        fails.append("word count %d < %d for %s mode" % (words, need, a.mode))
    stats["words"] = words

    cited = set()
    for cm in CITE.finditer(body_nc):
        cited |= expand(cm.group(1))
    bib_ids, bib_urls, dup = set(), {}, []
    for line in bib.splitlines():
        bm = BIB_LINE.match(line)
        if not bm:
            continue
        i = int(bm.group(1))
        if i in bib_ids:
            dup.append(i)
        bib_ids.add(i)
        um = URL.search(bm.group(2))
        if um:
            bib_urls[i] = norm(um.group(0))
        else:
            fails.append("bibliography [%d] has no URL" % i)
    if dup:
        fails.append("duplicate bibliography ids: %s" % sorted(set(dup)))
    missing = sorted(cited - bib_ids)
    if missing:
        fails.append("cited but not in bibliography: %s" % missing)
    unused = sorted(bib_ids - cited)
    if unused:
        warns.append("in bibliography but never cited: %s" % unused)
    if a.mode != "quick" and not cited:
        fails.append("no citations found")
    stats["cited"] = len(cited)
    stats["bib"] = len(bib_ids)

    reg = None
    if a.sources:
        try:
            with open(a.sources, encoding="utf-8") as f:
                reg = json.load(f)
        except (OSError, ValueError) as e:
            print("ERROR: cannot read registry: %s" % e, file=sys.stderr); sys.exit(2)
        approved = {s["id"]: s for s in reg["sources"]}
        dropped = {s["id"] for s in reg["dropped"]}
        bad = sorted(i for i in cited | bib_ids if i in dropped)
        if bad:
            fails.append("dropped sources resurrected: %s" % bad)
        unknown = sorted(i for i in cited | bib_ids if i not in approved and i not in dropped)
        if unknown:
            fails.append("ids not in registry: %s" % unknown)
        unread = sorted(i for i in cited if i in approved and not approved[i].get("fetched"))
        if unread:
            msg = "cited sources never read (snippet-only or unchecked): %s" % unread
            (warns if a.allow_unfetched else fails).append(msg)
        for i, u in bib_urls.items():
            if i in approved and norm(approved[i]["url"]) != u:
                fails.append("bibliography [%d] URL differs from registry" % i)
        if a.mode != "quick":
            doms = {approved[i]["domain"] for i in cited if i in approved}
            if cited and len(doms) < 2:
                warns.append("citations come from <2 domains")
        stats["domains"] = len({s["domain"] for s in approved.values()})

        # v3: anchor integrity is always checked
        for i, s in approved.items():
            if not s.get("fetched"):
                continue
            if s.get("anchor_sha256") and hash_anchor(s["anchor"]) != s["anchor_sha256"]:
                fails.append("[%d] anchor changed since it was recorded" % i)
            sp = s.get("snapshot_path")
            if sp:
                full = sp if os.path.isabs(sp) else os.path.join(os.path.dirname(os.path.abspath(a.sources)), sp)
                if not os.path.exists(full):
                    fails.append("[%d] snapshot missing: %s" % (i, sp))
                elif s.get("snapshot_sha256") and hash_file(full) != s["snapshot_sha256"]:
                    fails.append("[%d] snapshot changed since it was read" % i)
                else:
                    with open(full, encoding="utf-8", errors="replace") as f:
                        if norm_text(s["anchor"]) not in norm_text(f.read()):
                            fails.append("[%d] anchor no longer found in snapshot" % i)

    # claim ledger
    if a.sources:
        cpath = os.path.join(os.path.dirname(os.path.abspath(a.sources)), "claims.json")
        claims = []
        if os.path.exists(cpath):
            try:
                with open(cpath, encoding="utf-8") as f:
                    claims = json.load(f)
            except (OSError, ValueError):
                fails.append("claims.json unreadable")
        need_c = a.min_claims if a.min_claims is not None else MIN_CLAIMS[a.mode]
        ok = [c for c in claims if c.get("verdict") == "supported"]
        if len(ok) < need_c:
            fails.append("only %d verified claims in claims.json (need %d for %s mode)" % (len(ok), need_c, a.mode))
        flat = re.sub(r"\W+", " ", body_nc.lower())
        for c in claims:
            key = " ".join(re.sub(r"\W+", " ", c.get("text", "").lower()).split()[:12])
            if c.get("verdict") == "unsupported" and key and key in flat:
                fails.append("claim #%s was judged unsupported but is still in the report" % c.get("id"))
            elif c.get("verdict") == "partial" and key and key in flat:
                warns.append("claim #%s only partly supported: soften wording or add a qualifier" % c.get("id"))

    # v3 run manifest
    run = None
    if a.sources:
        rpath = os.path.join(os.path.dirname(os.path.abspath(a.sources)), "run.json")
        if os.path.exists(rpath):
            try:
                with open(rpath, encoding="utf-8") as f:
                    run = json.load(f)
            except (OSError, ValueError):
                fails.append("run.json unreadable")
    if run:
        counts, budget = run.get("counts", {}), run.get("budget", {})
        over = [k for k in ("searches", "reads") if counts.get(k, 0) > budget.get(k, 0)]
        if over:
            fails.append("budget exceeded: %s" % ", ".join(
                "%s %d/%d" % (k, counts[k], budget[k]) for k in over))
        qn = len(run.get("queries", []))
        minq = MIN_QUERIES.get(a.mode, 0)
        stats["queries"] = qn
        if qn < minq:
            msg = "query log has %d queries (need %d for %s mode): record searches with `sources.py query`" % (qn, minq, a.mode)
            (fails if a.strict else warns).append(msg)
        open_conflicts = [c for c in run.get("conflicts", []) if c.get("status") == "open"]
        stats["open_conflicts"] = len(open_conflicts)
        if open_conflicts:
            flat = re.sub(r"\W+", " ", body_nc.lower())
            disclosed = "conflict" in body_nc.lower() or any(
                " ".join(re.sub(r"\W+", " ", c.get("counter", "").lower()).split()[:8]) in flat
                for c in open_conflicts if c.get("counter"))
            if not disclosed:
                msg = "%d open conflict(s) not disclosed in the report" % len(open_conflicts)
                (fails if a.strict else warns).append(msg)

        # freshness + tier checks
        as_of = run.get("as_of", "")
        topic = run.get("topic", "general")
        half = HALF_LIFE.get(topic, HALF_LIFE["general"])
        approved = {s["id"]: s for s in reg["sources"]} if reg else {}
        stale = [i for i, s in approved.items() if i in cited and source_stale(s, _parse(as_of), half)]
        stats["stale"] = stale
        if cited and len(stale) / len(cited) > MAX_STALE_SHARE:
            msg = "%d/%d cited sources are stale for topic %s (>%d days)" % (
                len(stale), len(cited), topic, half)
            (fails if a.strict else warns).append(msg)
        tiers = {}
        for i in cited:
            if i in approved:
                t = source_tier(approved[i])
                tiers[t] = tiers.get(t, 0) + 1
        stats["tiers"] = tiers
        if cited:
            low_share = (tiers.get("low", 0) + tiers.get("community", 0)) / len(cited)
            if low_share > MAX_LOW_TIER_SHARE:
                msg = "community/low-tier sources are %.0f%% of citations (max %d%%)" % (
                    low_share * 100, MAX_LOW_TIER_SHARE * 100)
                (fails if a.strict else warns).append(msg)

    # uncited numeric sentences (heuristic)
    num_total = num_uncited = num_unver = 0
    for line in body_nc.splitlines():
        s = line.strip()
        if not s or s.startswith(("#", "|", ">", "---")):
            continue
        for sent in re.split(r"(?<=[.!?])\s+", s):
            if re.search(r"\d", sent) and len(sent.split()) > 5 and not re.match(r"^\W*(AS_OF|Mode|Confidence)", sent, re.I):
                num_total += 1
                if "[unverified]" in sent:
                    num_unver += 1
                elif not CITE.search(sent):
                    num_uncited += 1
    if num_total:
        ratio = num_uncited / num_total
        if num_unver / num_total > MAX_UNVERIFIED_NUMERIC and a.mode != "quick":
            fails.append("%d/%d numeric sentences are [unverified]: retrieve evidence or cut them" % (num_unver, num_total))
        if ratio > MAX_UNCITED_NUMERIC and a.mode != "quick":
            fails.append("%d/%d numeric sentences lack a citation (%.0f%%)" % (num_uncited, num_total, ratio * 100))
        elif num_uncited:
            warns.append("%d/%d numeric sentences lack a citation" % (num_uncited, num_total))
    stats["numeric_sentences"] = num_total
    stats["uncited_numeric"] = num_uncited

    stats["strict"] = a.strict
    if a.json:
        print(json.dumps({"pass": not fails, "mode": a.mode, "report": a.report,
                          "stats": stats, "fails": fails, "warns": warns}, indent=2))
    else:
        print("words=%d cited=%d bib=%d" % (words, len(cited), len(bib_ids)))
        for w in warns:
            print("WARN: " + w)
        for f in fails:
            print("FAIL: " + f)
        print("PASS" if not fails else "FAILED")
    sys.exit(1 if fails else 0)


def _parse(s):
    if ev:
        return ev.parse_date(s or "")
    from datetime import datetime
    for fmt in ("%Y-%m-%d", "%Y-%m", "%Y"):
        try:
            return datetime.strptime(s, fmt).date()
        except (ValueError, TypeError):
            pass
    return None


if __name__ == "__main__":
    main()
