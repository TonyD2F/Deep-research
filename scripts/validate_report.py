#!/usr/bin/env python3
"""Validate a research report against its citation registry.

Usage: validate_report.py report.md [--sources sources.json] [--mode standard]
Exit 0 = pass (warnings allowed), 1 = fail, 2 = usage error. Stdlib only.
"""
import argparse
import json
import os
import re
import sys

# Floors only catch empty/stub reports. Length is NOT a quality target (padding is an anti-pattern).
MIN_WORDS = {"quick": 60, "lite": 200, "standard": 300, "deep": 600, "ultradeep": 1000}
# Key claims that must be verified against a read source (claims.json) before delivery.
MIN_CLAIMS = {"quick": 0, "lite": 3, "standard": 6, "deep": 10, "ultradeep": 15}
MAX_UNCITED_NUMERIC = 0.10
MAX_UNVERIFIED_NUMERIC = 0.20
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


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("report")
    ap.add_argument("--sources")
    ap.add_argument("--mode", default="standard", choices=list(MIN_WORDS))
    ap.add_argument("--min-words", type=int)
    ap.add_argument("--allow-unfetched", action="store_true",
                    help="SCAN-only/degraded runs: cited snippet-only sources become warnings (state it in Limitations)")
    ap.add_argument("--min-claims", type=int, help="override minimum verified claims")
    a = ap.parse_args()
    try:
        text = open(a.report, encoding="utf-8").read()
    except OSError as e:
        print("ERROR: %s" % e); sys.exit(2)

    fails, warns = [], []
    if not text.strip():
        print("FAIL: empty report"); sys.exit(1)

    m = None
    for m in HEAD_BIB.finditer(text):
        pass  # last matching heading = bibliography
    body, bib = (text[:m.start()], text[m.end():]) if m else (text, "")
    if not m:
        fails.append("no Bibliography/References section")

    # strip code fences from body for analysis
    body_nc = re.sub(r"```.*?```", "", body, flags=re.S)

    # placeholders
    for pm in PLACEHOLDER.finditer(text):
        fails.append("placeholder text: %r" % pm.group(0)[:40])
        break

    # required sections (standard+)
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

    # word count
    words = len(re.findall(r"\w+", body_nc))
    need = a.min_words if a.min_words is not None else MIN_WORDS[a.mode]
    if words < need:
        fails.append("word count %d < %d for %s mode" % (words, need, a.mode))

    # citations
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

    # registry cross-check
    if a.sources:
        try:
            reg = json.load(open(a.sources, encoding="utf-8"))
        except (OSError, ValueError) as e:
            print("ERROR: cannot read registry: %s" % e); sys.exit(2)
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

    # claim ledger: key claims must have been verified against a read source
    if a.sources:
        cpath = os.path.join(os.path.dirname(os.path.abspath(a.sources)), "claims.json")
        claims = []
        if os.path.exists(cpath):
            try:
                claims = json.load(open(cpath, encoding="utf-8"))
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
                warns.append("claim #%s only partly supported: soften wording or add qualifier" % c.get("id"))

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

    print("words=%d cited=%d bib=%d" % (words, len(cited), len(bib_ids)))
    for w in warns:
        print("WARN: " + w)
    for f in fails:
        print("FAIL: " + f)
    if fails:
        sys.exit(1)
    print("PASS")


if __name__ == "__main__":
    main()
