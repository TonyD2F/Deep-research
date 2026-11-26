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

## Tier (derived, shown by `sources.py list`)
| Tier | Comes from | Use |
|---|---|---|
| primary | official, academic | load-bearing claims |
| quality | reputable journalism, analyst, practitioner docs | support and context |
| community | community type, forums, social | sentiment and leads only |
| low | Reddit/HN/X/Quora/social domains | never load-bearing |

`stats` warns above 20% community+low and fails under `--strict` above 40%. Mixing
in community signal is useful; letting it carry the answer is not.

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
Set `AS_OF` and `--topic` at init. Every citation shows source date. The topic
half-life (see `references/freshness.md`) flags stale sources mechanically; the
validator fails under `--strict` when more than 30% of cited sources are stale.
Fast-moving topics (AI, crypto, markets, security, regs) → prefer ≤3 months and say
so. Mark genuine standards/seminal work `--foundational`.

## Query log and budget
Every search is recorded before it runs: `sources.py query --text "…" --angle …`.
Exact repeats are refused, near-duplicates warn, and the per-mode cap is enforced.
`stats`, `budget`, and `validate_report.py --strict` all read the same `run.json`.
Running out of search budget is a signal to read and verify, not to bypass it.

## Proof of read and integrity
`read --id N --anchor "…"` stores a hash of the anchor. `verify-anchors` fails if the
anchor changed. When you can save page text, pass `--snapshot <file>`: the read is
refused unless the anchor appears in that snapshot, and later checks fail if the
snapshot changed.

## Community signal
Reddit/HN/X/YouTube/GitHub issues/Polymarket are valid for: what practitioners experience, emerging problems, sentiment, odds. Not valid as proof of facts. Weight by engagement and independence; cluster duplicates of the same story into one item; label `community`; pair with a primary source before asserting.

## Hallucination defense
Only URLs returned by tools, and cite only pages actually read (`fetched` + anchor). A live URL is necessary, not sufficient: the page must say what the claim says (claim ledger). DOIs/arXiv ids only if seen in a source. If a number isn't in notes → `[unverified]`. Re-fetch to confirm quotes. Never "complete" a citation from memory.
