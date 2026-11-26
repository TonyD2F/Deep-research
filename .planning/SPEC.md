# Spec: ultimate-deep-research v3 + Research mode

Date: 2026-11-26
Owner: TonyD2F
Repos: TonyD2F/Deep-research, TonyD2F/opencode-config

## Goal

Upgrade the research skill from prose-enforced to mechanically enforced quality, and add a
Research primary agent that runs research -> decision -> spec -> plan, then hands off to Build.

## Acceptance checks

1. `python3 -m unittest tests.test_skill -v` passes in Deep-research (v2 tests + new tests).
2. `research-planning/tests` passes.
3. A fixture run goes `init -> add -> query -> read -> claim -> conflict -> stats -> handoff ->
   validate --strict` with exit 0.
4. `sources.py budget` exits 1 when a cap is exceeded.
5. `sources.py verify-anchors` exits 1 on a tampered anchor or snapshot.
6. `validate_report.py --json` emits machine-readable output and keeps exit codes.
7. `check_plan.py` rejects a plan task without a verification step.
8. `~/.config/opencode/agents/RESEARCH.md` is discovered as a visible primary agent.
9. Both repos are pushed; config README has a dated change-log entry.

## Non-goals

- No network fetching inside the scripts (agents fetch; scripts record evidence).
- No changes to the scoring philosophy or the 8-phase pipeline.
- No new runtime dependencies; stdlib only.

## Design decisions

- New `run.json` manifest per research workdir: budget caps, query log, conflict ledger, stage.
- Enforcement is opt-in via `--strict` in the validator so old reports stay valid, but the
  skill instructs P7 to use `--strict`.
- Anchor proof: store SHA-256 of the anchor and optional page snapshot; re-verify mechanically.
- Source tiers derived from type/domain; freshness from topic half-life.
- `research-planning` is a second skill shipped in the same repo and installed alongside.
- Research agent is read-only for code; writes only research/docs/plans.
