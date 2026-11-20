#!/usr/bin/env python3
"""Disk-persisted citation registry for ultimate-deep-research.

Commands: init, add, fetched, claim, drop, list, stats, export.
Evidence model: a source is citable only after it was actually read (`fetched`, with a <=15-word anchor
phrase seen on the page); key claims are logged in claims.json with a verdict against that source.
Stdlib only. Registry file: <dir>/sources.json
"""
import argparse
import json
import os
import re
import sys
from collections import Counter
from urllib.parse import urlparse, urlunparse

TYPES = ["official", "academic", "secondary-industry", "journalism", "community", "other"]
ACCESS = ["public", "semi-public", "user-exclusive", "private-user-owned"]
MODES = ["quick", "lite", "standard", "deep", "ultradeep"]
VERDICTS = ["supported", "partial", "unsupported"]
MAX_ANCHOR_WORDS = 15

GATES = {
    # min_sources, min_domains, min_official_share (official+academic), max_single_domain_share, min_fetched_share
    # Counts are deliberately modest: more retrieval does not buy accuracy; claim verification does.
    "quick":     (3, 2, 0.00, 0.60, 0.50),
    "lite":      (5, 3, 0.20, 0.40, 0.60),
    "standard":  (10, 5, 0.30, 0.25, 0.70),
    "deep":      (16, 8, 0.35, 0.20, 0.75),
    "ultradeep": (24, 12, 0.40, 0.15, 0.80),
}

HIGH = ("arxiv.org", "doi.org", "nature.com", "science.org", "sec.gov", "ncbi.nlm.nih.gov",
        "who.int", "nih.gov", "ieee.org", "acm.org", "europa.eu", "springer.com", "sciencedirect.com")
NEWS = ("reuters.com", "apnews.com", "bbc.com", "bbc.co.uk", "nytimes.com", "ft.com", "wsj.com",
        "bloomberg.com", "economist.com", "theguardian.com", "washingtonpost.com")
LOW = ("reddit.com", "news.ycombinator.com", "x.com", "twitter.com", "quora.com", "facebook.com",
       "tiktok.com", "instagram.com")
MID = ("medium.com", "substack.com", "wikipedia.org", "linkedin.com")
DATE_RE = re.compile(r"^(\d{4}(-\d{2}(-\d{2})?)?|n\.d\.)$")


def die(msg, code=2):
    print("ERROR: " + msg, file=sys.stderr)
    sys.exit(code)


def path(d):
    return os.path.join(d, "sources.json")


def load(d):
    p = path(d)
    if not os.path.exists(p):
        die("no registry at %s (run init)" % p)
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def save(d, data):
    tmp = path(d) + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    os.replace(tmp, path(d))


def cpath(d):
    return os.path.join(d, "claims.json")


def load_claims(d):
    if not os.path.exists(cpath(d)):
        return []
    with open(cpath(d), encoding="utf-8") as f:
        return json.load(f)


def save_claims(d, claims):
    tmp = cpath(d) + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(claims, f, indent=2, ensure_ascii=False)
    os.replace(tmp, cpath(d))


def check_anchor(anchor):
    n = len((anchor or "").split())
    if n == 0:
        die("anchor required: a short phrase (<=%d words) you actually saw on the page" % MAX_ANCHOR_WORDS)
    if n > MAX_ANCHOR_WORDS:
        die("anchor too long (%d words > %d): copyright limit and proof-of-read need a short phrase" % (n, MAX_ANCHOR_WORDS))


def norm_url(u):
    p = urlparse(u.strip())
    host = (p.hostname or "").lower()
    if host.startswith("www."):
        host = host[4:]
    netloc = host + (":%d" % p.port if p.port and p.port not in (80, 443) else "")
    clean_path = p.path.rstrip("/") or ""
    return urlunparse((p.scheme.lower(), netloc, clean_path, "", p.query, ""))


def domain(u):
    h = (urlparse(u).hostname or "").lower()
    return h[4:] if h.startswith("www.") else h


def authority_guess(u):
    h = domain(u)
    if h.endswith((".gov", ".edu", ".int", ".gov.uk", ".ac.uk")) or any(h == x or h.endswith("." + x) for x in HIGH):
        return 9
    if any(h == x or h.endswith("." + x) for x in NEWS):
        return 7
    if h == "github.com" or h.endswith(".github.io") or h.startswith(("docs.", "developer.", "developers.")):
        return 7
    if any(h == x or h.endswith("." + x) for x in LOW):
        return 3
    if any(h == x or h.endswith("." + x) for x in MID):
        return 4
    return 5


def cmd_init(a):
    os.makedirs(os.path.join(a.dir, "notes"), exist_ok=True)
    if os.path.exists(path(a.dir)) and not a.force:
        die("registry exists; use --force to overwrite")
    save(a.dir, {"as_of": a.as_of, "mode": a.mode, "next_id": 1, "sources": [], "dropped": []})
    save_claims(a.dir, [])
    print("initialized %s (mode=%s as_of=%s)" % (path(a.dir), a.mode, a.as_of))


def cmd_add(a):
    d = load(a.dir)
    u = a.url.strip()
    if urlparse(u).scheme not in ("http", "https") or not urlparse(u).hostname:
        die("url must be http(s) with a host: %r" % u)
    if a.type not in TYPES:
        die("type must be one of %s" % TYPES)
    if a.access not in ACCESS:
        die("access must be one of %s" % ACCESS)
    if not DATE_RE.match(a.date):
        die("date must be YYYY, YYYY-MM, YYYY-MM-DD or n.d.")
    if a.authority is not None and not 1 <= a.authority <= 10:
        die("authority must be 1-10")
    if a.fetched:
        check_anchor(a.anchor)
    key = norm_url(u)
    for s in d["sources"] + d["dropped"]:
        if norm_url(s["url"]) == key:
            state = "dropped" if s in d["dropped"] else "approved"
            print("duplicate of [%d] (%s); not added" % (s["id"], state))
            return
    entry = {
        "id": d["next_id"], "url": u, "title": a.title, "type": a.type, "access": a.access,
        "date": a.date, "authority": a.authority if a.authority is not None else authority_guess(u),
        "task": a.task or "", "domain": domain(u),
        "fetched": bool(a.fetched), "anchor": (a.anchor or "") if a.fetched else "",
    }
    d["next_id"] += 1
    if a.access == "private-user-owned":
        entry["reason"] = "CIRCULAR: user-owned private source about the user's own assets"
        d["dropped"].append(entry)
        save(a.dir, d)
        print("REJECTED [%d] %s: circular verification" % (entry["id"], entry["reason"]))
        return
    d["sources"].append(entry)
    save(a.dir, d)
    print("added [%d] %s (authority %d)" % (entry["id"], domain(u), entry["authority"]))


def find_source(d, i):
    for s in d["sources"]:
        if s["id"] == i:
            return s
    return None


def cmd_fetched(a):
    d = load(a.dir)
    s = find_source(d, a.id)
    if not s:
        die("no approved source with id %d" % a.id)
    check_anchor(a.anchor)
    s["fetched"], s["anchor"] = True, a.anchor.strip()
    save(a.dir, d)
    print("marked [%d] as read" % a.id)


def cmd_claim(a):
    d = load(a.dir)
    if a.verdict not in VERDICTS:
        die("verdict must be one of %s" % VERDICTS)
    try:
        ids = [int(x) for x in a.ids.split(",") if x.strip()]
    except ValueError:
        die("--ids must be comma-separated integers")
    if not ids:
        die("--ids required")
    for i in ids:
        s = find_source(d, i)
        if not s:
            die("source [%d] is not an approved source" % i)
        if a.verdict != "unsupported" and not s.get("fetched"):
            die("source [%d] was never read (mark it with `fetched`); cannot verify a claim against it" % i)
    check_anchor(a.anchor) if a.verdict != "unsupported" else None
    claims = load_claims(a.dir)
    cid = max([c["id"] for c in claims], default=0) + 1
    claims.append({"id": cid, "text": a.text.strip(), "sources": ids, "verdict": a.verdict,
                   "anchor": (a.anchor or "").strip()})
    save_claims(a.dir, claims)
    print("claim #%d recorded: %s" % (cid, a.verdict))
    if a.verdict == "unsupported":
        print("-> remove or rewrite this claim in the report; the validator fails if its text remains")


def cmd_drop(a):
    d = load(a.dir)
    for i, s in enumerate(d["sources"]):
        if s["id"] == a.id:
            s["reason"] = a.reason
            d["dropped"].append(d["sources"].pop(i))
            save(a.dir, d)
            print("dropped [%d]: %s" % (a.id, a.reason))
            return
    die("no approved source with id %d" % a.id)


def cmd_list(a):
    d = load(a.dir)
    for s in d["sources"]:
        print("[%d] %s | %s | %s | %s | %s | auth %d | %s | %s" % (
            s["id"], s["title"], s["url"], s["type"], s["access"], s["date"], s["authority"], s["task"],
            "read" if s.get("fetched") else "SNIPPET-ONLY"))
    for s in d["dropped"]:
        print("x[%d] %s | %s | DROPPED: %s" % (s["id"], s["title"], s["url"], s.get("reason", "")))


def compute(d):
    srcs = d["sources"]
    n = len(srcs)
    doms = Counter(s["domain"] for s in srcs)
    official = sum(1 for s in srcs if s["type"] in ("official", "academic"))
    top_dom, top_n = (doms.most_common(1)[0] if doms else ("", 0))
    fetched = sum(1 for s in srcs if s.get("fetched"))
    return {
        "approved": n, "dropped": len(d["dropped"]), "domains": len(doms),
        "fetched_share": round(fetched / n, 3) if n else 0.0,
        "official_share": round(official / n, 3) if n else 0.0,
        "top_domain": top_dom, "top_domain_share": round(top_n / n, 3) if n else 0.0,
        "avg_authority": round(sum(s["authority"] for s in srcs) / n, 2) if n else 0.0,
        "types": dict(Counter(s["type"] for s in srcs)),
    }


def cmd_stats(a):
    d = load(a.dir)
    mode = a.mode or d.get("mode", "standard")
    if mode not in GATES:
        die("mode must be one of %s" % MODES)
    st = compute(d)
    min_n, min_dom, min_off, max_share, min_fetched = GATES[mode]
    fails = []
    if st["approved"] < min_n:
        fails.append("sources %d < %d" % (st["approved"], min_n))
    if st["domains"] < min_dom:
        fails.append("unique domains %d < %d" % (st["domains"], min_dom))
    if st["official_share"] < min_off:
        fails.append("official+academic share %.0f%% < %.0f%%" % (st["official_share"] * 100, min_off * 100))
    if st["approved"] and st["top_domain_share"] > max_share:
        fails.append("domain %s share %.0f%% > %.0f%%" % (st["top_domain"], st["top_domain_share"] * 100, max_share * 100))
    if st["approved"] and st["fetched_share"] < min_fetched:
        fails.append("read (fetched) share %.0f%% < %.0f%%: read the load-bearing sources instead of adding more" % (st["fetched_share"] * 100, min_fetched * 100))
    cl = load_claims(a.dir)
    st["claims"] = {v: sum(1 for c in cl if c["verdict"] == v) for v in VERDICTS}
    print(json.dumps(st, indent=2))
    if fails:
        print("GATES FAILED (%s mode): %s" % (mode, "; ".join(fails)))
        sys.exit(1)
    print("GATES PASSED (%s mode)" % mode)


def cmd_export(a):
    d = load(a.dir)
    for s in d["sources"]:
        print("[%d] %s. %s. %s" % (s["id"], s["title"], s["date"], s["url"]))


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    sp = ap.add_subparsers(dest="cmd", required=True)
    p = sp.add_parser("init"); p.add_argument("--dir", required=True); p.add_argument("--mode", default="standard", choices=MODES)
    p.add_argument("--as-of", required=True); p.add_argument("--force", action="store_true"); p.set_defaults(f=cmd_init)
    p = sp.add_parser("add"); p.add_argument("--dir", required=True); p.add_argument("--url", required=True)
    p.add_argument("--title", required=True); p.add_argument("--type", required=True)
    p.add_argument("--access", default="public"); p.add_argument("--date", default="n.d.")
    p.add_argument("--authority", type=int); p.add_argument("--task")
    p.add_argument("--fetched", action="store_true", help="page was actually read")
    p.add_argument("--anchor", help="<=15-word phrase seen on the page (required with --fetched)"); p.set_defaults(f=cmd_add)
    p = sp.add_parser("fetched"); p.add_argument("--dir", required=True); p.add_argument("--id", type=int, required=True)
    p.add_argument("--anchor", required=True); p.set_defaults(f=cmd_fetched)
    p = sp.add_parser("claim"); p.add_argument("--dir", required=True); p.add_argument("--text", required=True)
    p.add_argument("--ids", required=True); p.add_argument("--verdict", required=True, choices=VERDICTS)
    p.add_argument("--anchor", default=""); p.set_defaults(f=cmd_claim)
    p = sp.add_parser("drop"); p.add_argument("--dir", required=True); p.add_argument("--id", type=int, required=True)
    p.add_argument("--reason", required=True); p.set_defaults(f=cmd_drop)
    p = sp.add_parser("list"); p.add_argument("--dir", required=True); p.set_defaults(f=cmd_list)
    p = sp.add_parser("stats"); p.add_argument("--dir", required=True); p.add_argument("--mode", choices=MODES); p.set_defaults(f=cmd_stats)
    p = sp.add_parser("export"); p.add_argument("--dir", required=True); p.set_defaults(f=cmd_export)
    a = ap.parse_args()
    a.f(a)


if __name__ == "__main__":
    main()
