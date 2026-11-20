# Source governance

## Accessibility (tag every source)
| Tag | Meaning | Rule |
|---|---|---|
| public | open to anyone | always ok |
| semi-public | free registration / limited tier | ok, disclose |
| user-exclusive | user's paid/private data explicitly provided for researching third parties | ok, use it, cite as such |
| private-user-owned | user's own accounts when researching the user's own assets | FORBIDDEN as "findings" (circular verification) |

Circular verification ban: don't present what the user already knows about themselves as research results. Find public equivalents and report from an outside investigator's view. If no public footprint exists, say "no public information found", list what was checked, don't fill gaps with speculation or domain-registration inference.

## Type (tag every source)
official · academic · secondary-industry · journalism · community · other.

## Authority rubric (1-10)
10 primary standards/statutes/filings/peer-reviewed with data · 8-9 official docs, regulator, major journal/preprint with strong method · 6-7 reputable journalism, analyst reports, established technical blogs by practitioners · 4-5 vendor marketing with data, Wikipedia (use as pointer), industry blogs · 2-3 forums/social (valid for sentiment/anecdote only) · 1 anonymous/unverifiable/AI-generated/SEO farm.
Adjust ±2 for method transparency, conflicts of interest, recency, and track record. `scripts/sources.py` guesses from domain; override with judgment.

## Gates (enforced by `sources.py stats`)
| | Quick | Lite | Standard | Deep | UltraDeep |
|---|---|---|---|---|---|
| min sources | 3 | 5 | 10 | 16 | 24 |
| min unique domains | 2 | 3 | 5 | 8 | 12 |
| min official+academic share | 0 | 20% | 30% | 35% | 40% |
| max single-domain share | 60% | 40% | 25% | 20% | 15% |
| min read (fetched) share | 50% | 60% | 70% | 75% | 80% |
Counts are deliberately modest: more retrieval does not improve accuracy, verified claims do. Fail a gate → diagnose (read what you have; targeted searches for missing domains/types; ≤~5 extra calls), else disclose in Limitations. Never pad with weak sources to pass.

## Freshness
Set `AS_OF`. Every citation shows source date. Flag stale: news/market data >6 months, tech/product docs >12 months, studies >3 years (unless foundational). Fast-moving topics (AI, crypto, markets, security, regs) → prefer ≤3 months and say so.

## Community signal
Reddit/HN/X/YouTube/GitHub issues/Polymarket are valid for: what practitioners experience, emerging problems, sentiment, odds. Not valid as proof of facts. Weight by engagement and independence; cluster duplicates of the same story into one item; label `community`; pair with a primary source before asserting.

## Hallucination defense
Only URLs returned by tools, and cite only pages actually read (`fetched` + anchor). A live URL is necessary, not sufficient: the page must say what the claim says (claim ledger). DOIs/arXiv ids only if seen in a source. If a number isn't in notes → `[unverified]`. Re-fetch to confirm quotes. Never "complete" a citation from memory.
