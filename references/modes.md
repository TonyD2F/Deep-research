# Mode playbooks

## Recency lens (adapted from last30days)
Use when the user wants "what's happening now / last 30 days / latest / what are people saying".
1. Resolve who/what matters first: official handles, repos, subreddits, channels, tickers, competitors. Search exact names.
2. Query in parallel: web/news, Reddit, Hacker News, GitHub (issues, releases, stars via API), YouTube (transcripts if a tool exists), X/Bluesky, arXiv/Techmeme (free), prediction markets (odds backed by money) where relevant. Use whatever the environment offers; if a dedicated tool like the `last30days` skill/plugin is installed, call it for the community layer (`npx skills add mvanhorn/last30days-skill -g`).
3. Score by engagement + recency + independence; apply a relevance floor so a viral off-topic post can't hijack results; cluster the same story across platforms into one item.
4. Output: what changed in the window, what the community thinks (label `community`), numbers pulled live, disagreements, what's rumor vs confirmed. Date everything. Pair community claims with a primary source before asserting.
5. Watchlist (optional): save the brief to disk; on re-run diff against the previous brief and report only deltas.

## Enterprise (one company) — from daymade
Confirm exact legal entity (parent vs subsidiary) and depth. Six dimensions as parallel tasks: D1 fundamentals (entity, founding, funding, ownership) · D2 business & products (segments, revenue structure) · D3 competitive position (rank, rivals, barriers) · D4 financials & operations (3-year, efficiency) · D5 last-6-months developments · D6 proprietary/user-supplied sources (or state the limitation).
Frameworks: SWOT (each entry evidence+source+impact) · barrier score across 7 dimensions (weighted, A+…C) · risk matrix of 8 categories (probability × impact → R/Y/G) · weighted scorecard. Key figures need ≥2 independent sources; mark speculation. If no public footprint: report "no public information", list checks, stop; never infer from a domain record.
Template chapters: Overview · Business · Market · Financials · Risks · Recent developments · Assessment · Appendices (sources, glossary, disclaimer).

## Compare (X vs Y)
Define criteria from the user's decision first (not generic). One task per option plus one for head-to-head benchmarks/migrations. Output: verdict first (conditional: "choose X if…, Y if…"), matrix with sourced cells and dates, switching costs, failure modes, what would change the verdict. Pull live numbers (stars, versions, prices) from primary pages; never from memory.

## Discovery (what's trending / what exists)
Sweep multiple trend sources, nominate candidates, judge for substance vs hype, rank by momentum with cross-source numbers, give a verify-next query for each. Trending GitHub: use gittrend.io and trendshift.io rather than github.com/trending (stale cache). Every listed item: key features + working URL.

## Structured-list (outline → deep, human-in-the-loop; from Weizhena)
Phase A: produce outline = items × fields (JSON/table) from light research; show to user for add/remove items/fields. Phase B: one subagent per item (parallel batches), fill every field with sources, mark unknown as `unknown` (never guess), save per-item JSON. Phase C: merge into a report + CSV. Use for "list/compare 20 tools", market maps, vendor sweeps.

## Academic
Search arXiv, Semantic Scholar/OpenAlex, PubMed, publisher pages. Record DOI only if seen. Rate evidence: RCT/meta-analysis > cohort > case > expert opinion; preprints flagged. Note sample sizes, effect sizes, conflicts of interest, replication. State what's established vs contested. Health/legal/financial topics: add caveat, no individualized advice.

## Fact-check (claims in, verdicts out)
For each claim: restate, find primary evidence for and against, verdict (True / Mostly true / Mixed / Mostly false / False / Unverifiable) with sources and dates, and what context is missing.
