#!/usr/bin/env python3
"""Disk-persisted evidence registry for ultimate-deep-research v3.

Commands: init, add, fetched|read, query, claim, conflict, drop, list, stats,
budget, verify-anchors, handoff, export.

Evidence model: a source is citable only after it was actually read (`read`, with a
<=15-word anchor phrase seen on the page); key claims are logged in claims.json with
a verdict against that source. run.json holds the budget caps, the query log and the
conflict ledger, so the skill's limits are checkable instead of aspirational.

Stdlib only. Files: <dir>/sources.json, claims.json, run.json, handoff.json
"""
import argparse
import hashlib
import json
import os
import re
import sys
from collections import Counter
from datetime import datetime, timezone
from urllib.parse import urlparse, urlunparse

VERSION = "3.0.0"

TYPES = ["official", "academic", "secondary-industry", "journalism", "community", "other"]
ACCESS = ["public", "semi-public", "user-exclusive", "private-user-owned"]
MODES = ["quick", "lite", "standard", "deep", "ultradeep"]
VERDICTS = ["supported", "partial", "unsupported"]
CONFLICT_STATES = ["open", "resolved", "definitional"]
TIERS = ["primary", "quality", "community", "low"]
MAX_ANCHOR_WORDS = 15

# searches, reads (page fetches). Tool-call caps live in SKILL.md; these are the
# retrieval portions the registry can actually count.
BUDGET = {
    "quick":     (6, 3),
    "lite":      (10, 5),
    "standard":  (20, 12),
    "deep":      (35, 22),
    "ultradeep": (60, 35),
}
MIN_QUERIES = {"quick": 2, "lite": 4, "standard": 8, "deep": 12, "ultradeep": 18}

GATES = {
    # min_sources, min_domains, min_official_share (official+academic), max_single_domain_share, min_fetched_share
    # Counts are deliberately modest: more retrieval does not buy accuracy; claim verification does.
    "quick":     (3, 2, 0.00, 0.60, 0.50),
    "lite":      (5, 3, 0.20, 0.40, 0.60),
    "standard":  (10, 5, 0.30, 0.25, 0.70),
    "deep":      (16, 8, 0.35, 0.20, 0.75),
    "ultradeep": (24, 12, 0.40, 0.15, 0.80),
}

# Topic half-lives in days, used to flag stale load-bearing sources.
HALF_LIFE = {
    "ai": 180,
    "software": 365,
    "security": 180,
    "crypto": 120,
    "markets": 180,
    "finance": 365,
    "law": 730,
    "medicine": 1095,
    "science": 1825,
    "hardware": 365,
    "general": 540,
}

HIGH = ("arxiv.org", "doi.org", "nature.com", "science.org", "sec.gov", "ncbi.nlm.nih.gov",
        "who.int", "nih.gov", "ieee.org", "acm.org", "europa.eu", "springer.com", "sciencedirect.com")
NEWS = ("reuters.com", "apnews.com", "bbc.com", "bbc.co.uk", "nytimes.com", "ft.com", "wsj.com",
        "bloomberg.com", "economist.com", "theguardian.com", "washingtonpost.com")
LOW = ("reddit.com", "news.ycombinator.com", "x.com", "twitter.com", "quora.com", "facebook.com",
       "tiktok.com", "instagram.com")
MID = ("medium.com", "substack.com", "wikipedia.org", "linkedin.com")
DATE_RE = re.compile(r"^(\d{4}(-\d{2}(-\d{2})?)?|n\.d\.)$")
STOPWORDS = {"the", "a", "an", "of", "for", "and", "or", "to", "in", "on", "with", "is", "are",
             "what", "how", "why", "best", "latest", "vs", "about", "from"}


def die(msg, code=2):
    print("ERROR: " + msg, file=sys.stderr)
    sys.exit(code)


def now():
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def path(d):
    return os.path.join(d, "sources.json")


def run_path(d):
    return os.path.join(d, "run.json")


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


def load_run(d, required=False):
    p = run_path(d)
    if not os.path.exists(p):
        if required:
            die("no run manifest at %s (run init)" % p)
        return None
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def save_run(d, data):
    tmp = run_path(d) + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    os.replace(tmp, run_path(d))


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


def norm_text(s):
    return " ".join((s or "").lower().split())


def hash_anchor(anchor):
    return hashlib.sha256(norm_text(anchor).encode("utf-8")).hexdigest()


def hash_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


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


def host_in(h, group):
    return any(h == x or h.endswith("." + x) for x in group)


def is_low(host):
    return host_in(host, LOW)


def tier_of(s):
    if s.get("tier") in TIERS:
        return s["tier"]
    h = s.get("domain") or domain(s.get("url", ""))
    if s.get("type") in ("official", "academic"):
        return "primary"
    if is_low(h):
        return "low"
    if s.get("type") == "community":
        return "community"
    return "quality"


def authority_guess(u):
    h = domain(u)
    if h.endswith((".gov", ".edu", ".int", ".gov.uk", ".ac.uk")) or host_in(h, HIGH):
        return 9
    if host_in(h, NEWS):
        return 7
    if h == "github.com" or h.endswith(".github.io") or h.startswith(("docs.", "developer.", "developers.")):
        return 7
    if host_in(h, LOW):
        return 3
    if host_in(h, MID):
        return 4
    return 5


def parse_date(s):
    for fmt in ("%Y-%m-%d", "%Y-%m", "%Y"):
        try:
            return datetime.strptime(s, fmt).date()
        except (ValueError, TypeError):
            continue
    return None


def stale_ids(d, run=None):
    """Sources older than the topic half-life. Undated sources are reported separately."""
    run = run or load_run(d) or {}
    topic = run.get("topic", "general")
    half = HALF_LIFE.get(topic, HALF_LIFE["general"])
    as_of = parse_date((run or {}).get("as_of", "")) or datetime.now(timezone.utc).date()
    stale, undated = [], []
    for s in d["sources"]:
        if s.get("foundational"):
            continue
        dt = parse_date(s.get("date", "n.d."))
        if not dt:
            undated.append(s["id"])
        elif (as_of - dt).days > half:
            stale.append(s["id"])
    return stale, undated, half, topic


def q_tokens(t):
    return {w for w in re.findall(r"[a-z0-9]+", (t or "").lower()) if w not in STOPWORDS and len(w) > 1}


def q_norm(t):
    return " ".join(re.findall(r"[a-z0-9]+", (t or "").lower()))


def jaccard(a, b):
    ta, tb = q_tokens(a), q_tokens(b)
    if not ta or not tb:
        return 0.0
    return len(ta & tb) / len(ta | tb)


def budget_for(mode):
    s, r = BUDGET.get(mode, BUDGET["standard"])
    return {"searches": s, "reads": r}


def cmd_init(a):
    os.makedirs(os.path.join(a.dir, "notes"), exist_ok=True)
    if os.path.exists(path(a.dir)) and not a.force:
        die("registry exists; use --force to overwrite")
    if a.topic not in HALF_LIFE:
        die("topic must be one of %s" % sorted(HALF_LIFE))
    save(a.dir, {"as_of": a.as_of, "mode": a.mode, "next_id": 1, "sources": [], "dropped": []})
    save_claims(a.dir, [])
    b = budget_for(a.mode)
    if a.searches is not None:
        b["searches"] = a.searches
    if a.reads is not None:
        b["reads"] = a.reads
    save_run(a.dir, {
        "version": 3, "as_of": a.as_of, "mode": a.mode, "topic": a.topic,
        "created": now(), "budget": b, "counts": {"searches": 0, "reads": 0, "claims": 0},
        "queries": [], "conflicts": [], "stage": "P0", "report": "",
    })
    print("initialized %s (mode=%s topic=%s as_of=%s budget=%s/%s)" % (
        path(a.dir), a.mode, a.topic, a.as_of, b["searches"], b["reads"]))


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
    h = domain(u)
    entry = {
        "id": d["next_id"], "url": u, "title": a.title, "type": a.type, "access": a.access,
        "date": a.date, "authority": a.authority if a.authority is not None else authority_guess(u),
        "task": a.task or "", "domain": h,
        "tier": "primary" if a.type in ("official", "academic") else ("community" if a.type == "community" or is_low(h) else "quality"),
        "foundational": bool(a.foundational),
        "fetched": bool(a.fetched), "anchor": (a.anchor or "").strip() if a.fetched else "",
        "anchor_sha256": hash_anchor(a.anchor) if a.fetched else "",
        "read_at": now() if a.fetched else "",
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
    print("added [%d] %s (authority %d, %s)" % (entry["id"], h, entry["authority"], entry["tier"]))
    if a.fetched:
        run = load_run(a.dir)
        if run:
            run["counts"]["reads"] += 1
            save_run(a.dir, run)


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
    was_fetched = bool(s.get("fetched"))
    snap_text = None
    if a.snapshot:
        sp = a.snapshot
        if not os.path.isabs(sp):
            sp = os.path.join(os.getcwd(), sp)
        if not os.path.exists(sp):
            die("snapshot not found: %s" % sp)
        with open(sp, encoding="utf-8", errors="replace") as f:
            snap_text = f.read()
        if norm_text(a.anchor) not in norm_text(snap_text):
            die("anchor not found in snapshot: the phrase you claim to have read is not in %s" % sp)
        s["snapshot_path"] = os.path.relpath(sp, os.path.abspath(a.dir))
        s["snapshot_sha256"] = hash_file(sp)
    s["fetched"], s["anchor"] = True, a.anchor.strip()
    s["anchor_sha256"] = hash_anchor(a.anchor)
    s["read_at"] = now()
    save(a.dir, d)
    run = load_run(a.dir)
    if run and not was_fetched:
        run["counts"]["reads"] += 1
        run.setdefault("reads", []).append({"id": a.id, "at": s["read_at"]})
        if run["counts"]["reads"] > run["budget"]["reads"]:
            print("WARN: reads %d/%d over budget" % (run["counts"]["reads"], run["budget"]["reads"]))
        save_run(a.dir, run)
    print("marked [%d] as read%s" % (a.id, " (snapshot verified)" if snap_text is not None else ""))


def cmd_query(a):
    run = load_run(a.dir, required=True)
    text = (a.text or "").strip()
    if not text:
        die("--text required")
    cap = run["budget"]["searches"]
    for i, q in enumerate(run["queries"], 1):
        if q_norm(q["text"]) == q_norm(text):
            if a.allow_duplicate:
                print("WARN: exact repeat of query #%d; allowed via --allow-duplicate" % i)
                break
            die("query #%d is an exact repeat: %r\nChange the terms, angle, or source type instead of re-running it." % (i, q["text"]))
    for i, q in enumerate(run["queries"], 1):
        if jaccard(q["text"], text) >= 0.8:
            print("WARN: near-duplicate of query #%d (%.0f%% token overlap): %r" % (i, jaccard(q["text"], text) * 100, q["text"]))
    if run["counts"]["searches"] >= cap and not a.force:
        die("search budget exhausted (%d/%d): stop searching, read load-bearing sources and verify claims.\n"
            "Use --force only for a documented gap-fix loop." % (run["counts"]["searches"], cap))
    run["queries"].append({"id": len(run["queries"]) + 1, "text": text, "angle": a.angle or "",
                           "at": now(), "stage": a.stage or run.get("stage", "P2")})
    run["counts"]["searches"] += 1
    save_run(a.dir, run)
    print("query #%d recorded (%d/%d)%s" % (len(run["queries"]), run["counts"]["searches"], cap,
                                            " OVER BUDGET" if run["counts"]["searches"] > cap else ""))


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
            die("source [%d] was never read (mark it with `read`); cannot verify a claim against it" % i)
    check_anchor(a.anchor) if a.verdict != "unsupported" else None
    claims = load_claims(a.dir)
    cid = max([c["id"] for c in claims], default=0) + 1
    claims.append({"id": cid, "text": a.text.strip(), "sources": ids, "verdict": a.verdict,
                   "anchor": (a.anchor or "").strip(), "at": now()})
    save_claims(a.dir, claims)
    run = load_run(a.dir)
    if run:
        run["counts"]["claims"] += 1
        save_run(a.dir, run)
    print("claim #%d recorded: %s" % (cid, a.verdict))
    if a.verdict == "unsupported":
        print("-> remove or rewrite this claim in the report; the validator fails if its text remains")


def cmd_conflict(a):
    run = load_run(a.dir, required=True)
    d = load(a.dir)
    if a.status not in CONFLICT_STATES:
        die("status must be one of %s" % CONFLICT_STATES)
    try:
        ids = [int(x) for x in a.ids.split(",") if x.strip()]
    except ValueError:
        die("--ids must be comma-separated integers")
    for i in ids:
        if not find_source(d, i):
            die("source [%d] is not an approved source" % i)
    cid = max([c["id"] for c in run["conflicts"]], default=0) + 1
    run["conflicts"].append({"id": cid, "claim": a.claim.strip(), "counter": a.counter.strip(),
                             "sources": ids, "status": a.status, "note": (a.note or "").strip(),
                             "at": now()})
    save_run(a.dir, run)
    print("conflict #%d recorded: %s" % (cid, a.status))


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
        print("[%d] %s | %s | %s | %s | %s | auth %d | %s | %s | %s" % (
            s["id"], s["title"], s["url"], s["type"], s["access"], s["date"], s["authority"], s["task"],
            tier_of(s), "read" if s.get("fetched") else "SNIPPET-ONLY"))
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
        "tiers": dict(Counter(tier_of(s) for s in srcs)),
    }


def cmd_stats(a):
    d = load(a.dir)
    run = load_run(a.dir)
    mode = a.mode or (run or {}).get("mode") or d.get("mode", "standard")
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

    stale, undated, half, topic = stale_ids(d, run)
    st["freshness"] = {"topic": topic, "half_life_days": half, "stale": stale,
                       "undated": undated,
                       "stale_share": round(len(stale) / st["approved"], 3) if st["approved"] else 0.0}

    if run:
        budget = run["budget"]
        counts = run["counts"]
        over = [k for k in ("searches", "reads") if counts.get(k, 0) > budget.get(k, 0)]
        st["budget"] = {"budget": budget, "counts": counts, "over": over}
        qs = run.get("queries", [])
        st["queries"] = {"count": len(qs), "min": MIN_QUERIES.get(mode, 0),
                         "angles": dict(Counter(q.get("angle", "") for q in qs))}
        st["conflicts"] = {"open": sum(1 for c in run.get("conflicts", []) if c["status"] == "open"),
                           "total": len(run.get("conflicts", []))}
        if over:
            msg = "budget exceeded: %s" % ", ".join("%s %d/%d" % (k, counts[k], budget[k]) for k in over)
            if a.strict:
                fails.append(msg)
            else:
                print("WARN: " + msg)

    tier_total = st["approved"] or 1
    low_share = (st["tiers"].get("low", 0) + st["tiers"].get("community", 0)) / tier_total
    st["low_tier_share"] = round(low_share, 3)
    if st["approved"] and low_share > 0.4:
        if a.strict:
            fails.append("community/low-tier share %.0f%% > 40%%" % (low_share * 100))
        else:
            print("WARN: community/low-tier share %.0f%% > 40%%" % (low_share * 100))
    elif st["approved"] and low_share > 0.2:
        print("WARN: community/low-tier share %.0f%% > 20%%" % (low_share * 100))
    if undated:
        print("WARN: undated sources: %s" % undated)

    print(json.dumps(st, indent=2))
    if fails:
        print("GATES FAILED (%s mode): %s" % (mode, "; ".join(fails)))
        sys.exit(1)
    print("GATES PASSED (%s mode)" % mode)


def cmd_budget(a):
    run = load_run(a.dir, required=True)
    counts, budget = run["counts"], run["budget"]
    report = {"budget": budget, "counts": counts, "over": [], "pct": {}}
    for k in ("searches", "reads"):
        cap = budget.get(k, 0)
        report["pct"][k] = round(counts.get(k, 0) / cap, 3) if cap else 0.0
        if counts.get(k, 0) > cap:
            report["over"].append(k)
    print(json.dumps(report, indent=2))
    if report["over"]:
        print("BUDGET EXCEEDED: %s" % ", ".join(report["over"]))
        sys.exit(1)
    print("BUDGET OK")


def cmd_verify_anchors(a):
    d = load(a.dir)
    problems = []
    checked = 0
    for s in d["sources"]:
        if not s.get("fetched"):
            continue
        checked += 1
        if s.get("anchor_sha256") and hash_anchor(s["anchor"]) != s["anchor_sha256"]:
            problems.append("[%d] anchor changed since it was recorded" % s["id"])
        sp = s.get("snapshot_path")
        if sp:
            full = sp if os.path.isabs(sp) else os.path.join(os.path.abspath(a.dir), sp)
            if not os.path.exists(full):
                problems.append("[%d] snapshot missing: %s" % (s["id"], sp))
            elif s.get("snapshot_sha256") and hash_file(full) != s["snapshot_sha256"]:
                problems.append("[%d] snapshot changed since it was read" % s["id"])
            else:
                with open(full, encoding="utf-8", errors="replace") as f:
                    if norm_text(s["anchor"]) not in norm_text(f.read()):
                        problems.append("[%d] anchor no longer found in snapshot" % s["id"])
    print("checked %d read sources; %d problem(s)" % (checked, len(problems)))
    for p in problems:
        print("FAIL: " + p)
    if problems:
        sys.exit(1)
    print("ANCHORS OK")


def cmd_handoff(a):
    d = load(a.dir)
    run = load_run(a.dir, required=True)
    report = a.report or run.get("report", "")
    if not report:
        die("--report required (path to the validated report)")
    if not os.path.isabs(report):
        report = os.path.join(os.getcwd(), report)
    if not os.path.exists(report):
        die("report not found: %s" % report)
    st = compute(d)
    cl = load_claims(a.dir)
    stale, undated, half, topic = stale_ids(d, run)
    open_conflicts = [c for c in run.get("conflicts", []) if c["status"] == "open"]
    with open(report, encoding="utf-8", errors="replace") as f:
        report_text = f.read()
    flat = re.sub(r"\W+", " ", report_text.lower())
    disclosed = "conflict" in report_text.lower() or any(
        " ".join(re.sub(r"\W+", " ", c.get("counter", "").lower()).split()[:8]) in flat
        for c in open_conflicts if c.get("counter"))
    payload = {
        "version": 3, "question": a.question.strip(), "as_of": run["as_of"],
        "mode": run["mode"], "topic": topic, "report": os.path.relpath(report, os.path.abspath(a.dir)),
        "created": now(), "conflicts_disclosed": disclosed,
        "sources": {"approved": st["approved"], "domains": st["domains"],
                    "read_share": st["fetched_share"], "tiers": st["tiers"]},
        "claims": {v: sum(1 for c in cl if c["verdict"] == v) for v in VERDICTS},
        "conflicts": {"open": len(open_conflicts), "total": len(run.get("conflicts", [])),
                      "items": open_conflicts},
        "freshness": {"topic": topic, "half_life_days": half, "stale": stale, "undated": undated},
        "open_questions": a.open_question or [],
        "budget": {"budget": run["budget"], "counts": run["counts"]},
    }
    out = os.path.join(a.dir, "handoff.json")
    with open(out + ".tmp", "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2, ensure_ascii=False)
    os.replace(out + ".tmp", out)
    print("handoff written: %s" % out)
    print("question: %s" % payload["question"])
    print("report: %s | claims: %s | open conflicts: %d" % (
        payload["report"], payload["claims"], len(open_conflicts)))
    if open_conflicts and not disclosed:
        print("WARN: %d open conflict(s) are not disclosed in the report" % len(open_conflicts))
    if a.strict and open_conflicts:
        sys.exit(1)


def cmd_export(a):
    d = load(a.dir)
    for s in d["sources"]:
        print("[%d] %s. %s. %s" % (s["id"], s["title"], s["date"], s["url"]))


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--version", action="version", version="%(prog)s " + VERSION)
    sp = ap.add_subparsers(dest="cmd", required=True)
    p = sp.add_parser("init"); p.add_argument("--dir", required=True); p.add_argument("--mode", default="standard", choices=MODES)
    p.add_argument("--as-of", required=True); p.add_argument("--topic", default="general", choices=sorted(HALF_LIFE))
    p.add_argument("--searches", type=int, help="override search budget"); p.add_argument("--reads", type=int, help="override read budget")
    p.add_argument("--force", action="store_true"); p.set_defaults(f=cmd_init)
    p = sp.add_parser("add"); p.add_argument("--dir", required=True); p.add_argument("--url", required=True)
    p.add_argument("--title", required=True); p.add_argument("--type", required=True)
    p.add_argument("--access", default="public"); p.add_argument("--date", default="n.d.")
    p.add_argument("--authority", type=int); p.add_argument("--task")
    p.add_argument("--fetched", action="store_true", help="page was actually read")
    p.add_argument("--foundational", action="store_true", help="exempt from staleness (e.g. a standard or seminal paper)")
    p.add_argument("--anchor", help="<=15-word phrase seen on the page (required with --fetched)"); p.set_defaults(f=cmd_add)
    for name in ("fetched", "read"):
        p = sp.add_parser(name); p.add_argument("--dir", required=True); p.add_argument("--id", type=int, required=True)
        p.add_argument("--anchor", required=True); p.add_argument("--snapshot", help="saved page text; anchor must appear in it")
        p.set_defaults(f=cmd_fetched)
    p = sp.add_parser("query"); p.add_argument("--dir", required=True); p.add_argument("--text", required=True)
    p.add_argument("--angle", default=""); p.add_argument("--stage", default="")
    p.add_argument("--allow-duplicate", action="store_true"); p.add_argument("--force", action="store_true")
    p.set_defaults(f=cmd_query)
    p = sp.add_parser("claim"); p.add_argument("--dir", required=True); p.add_argument("--text", required=True)
    p.add_argument("--ids", required=True); p.add_argument("--verdict", required=True, choices=VERDICTS)
    p.add_argument("--anchor", default=""); p.set_defaults(f=cmd_claim)
    p = sp.add_parser("conflict"); p.add_argument("--dir", required=True); p.add_argument("--claim", required=True)
    p.add_argument("--counter", required=True); p.add_argument("--ids", required=True)
    p.add_argument("--status", default="open", choices=CONFLICT_STATES); p.add_argument("--note", default="")
    p.set_defaults(f=cmd_conflict)
    p = sp.add_parser("drop"); p.add_argument("--dir", required=True); p.add_argument("--id", type=int, required=True)
    p.add_argument("--reason", required=True); p.set_defaults(f=cmd_drop)
    p = sp.add_parser("list"); p.add_argument("--dir", required=True); p.set_defaults(f=cmd_list)
    p = sp.add_parser("stats"); p.add_argument("--dir", required=True); p.add_argument("--mode", choices=MODES)
    p.add_argument("--strict", action="store_true"); p.set_defaults(f=cmd_stats)
    p = sp.add_parser("budget"); p.add_argument("--dir", required=True); p.set_defaults(f=cmd_budget)
    p = sp.add_parser("verify-anchors"); p.add_argument("--dir", required=True); p.set_defaults(f=cmd_verify_anchors)
    p = sp.add_parser("handoff"); p.add_argument("--dir", required=True); p.add_argument("--question", required=True)
    p.add_argument("--report", required=True); p.add_argument("--open-question", action="append")
    p.add_argument("--strict", action="store_true"); p.set_defaults(f=cmd_handoff)
    p = sp.add_parser("export"); p.add_argument("--dir", required=True); p.set_defaults(f=cmd_export)
    a = ap.parse_args()
    a.f(a)


if __name__ == "__main__":
    main()
