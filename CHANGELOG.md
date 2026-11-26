# v3.0.0 — 2026-11-26
- New `run.json` manifest: per-mode search/read budgets, query log, conflict ledger,
  topic half-life, stage, and report pointer. `init --topic` selects freshness policy.
- `sources.py`: new `query`, `conflict`, `budget`, `verify-anchors`, `handoff` commands;
  `read` alias for `fetched` with optional `--snapshot` (anchor must appear in the
  saved page); anchor SHA-256 hashes; `tier` and `foundational` source flags;
  `stats` reports tiers, freshness, budget, queries and conflicts.
- Query discipline: exact repeats refused, near-duplicates warned, budgets enforced.
- `validate_report.py`: `--strict` gates budget, query-log minimum, conflict
  disclosure, stale-share ≤30%, community/low-tier share ≤40%; `--json` output;
  anchor/snapshot integrity checked by default.
- New `research-planning` skill: decision memo → spec → stress test → plan; ships its
  own `check_plan.py` gate requiring evidence, options, pass/fail acceptance checks,
  and a Verify: command per task.
- New references: `freshness.md`, `handoff.md`, `research-planning/references/planning-chain.md`.
  New templates: `decision_memo.md`, `spec.md`, `plan.md`.
- Tests: 23 → 37 research tests (14 fast in-process v3 tests) plus 10 planning tests.
- Docs: README and SKILL.md updated for v3 and the OpenCode Research mode.

# v2
- validator: fails on cited-but-unread sources; claim ledger minimums per mode; unsupported claims must be removed; uncited-number tolerance 35% -> 10%; [unverified] capped at 20% of numeric sentences; word counts are stub floors only (no padding incentive)
- sources.py: `fetched`, `claim` commands; read-share gate; `lite` mode; source-count gates lowered (std 12->10, deep 20->16, ultra 30->24)
- SKILL.md: Lite mode (free-plan default) + hard tool-call caps; counter-review = real issues or disconfirming searches (no >=3 quota); fix cycles 3->2; P7 rewritten around claim verification
- tests: 15 -> 23 (incl. regression: fabricated claim on unread URLs now FAILS)
