# Plan: <topic>

**Decision:** <one line from decision_memo.md>
**Spec:** `spec.md` · **Evidence:** `research/<slug>_<date>/handoff.json`

## Goal

<one sentence: the end state this plan produces>

## Evidence

- Report: `research/<slug>_<date>/report.md`
- Handoff: `research/<slug>_<date>/handoff.json`
- Load-bearing finding: <claim> [n]

## Options

| Option | What it buys | Cost / risk | Evidence |
|---|---|---|---|
| A (chosen) | | | [n] |
| B (rejected) | | | [n] |

## Tasks

1. **<task name>** — <objective>
   Files: `path/to/file`
   Depends on: none
   Verify: `command` exits 0 and <specific result>
   Evidence: [n]

2. **<task name>** — <objective>
   Files: `path/to/file`
   Depends on: 1
   Verify: `command` exits 0 and <specific result>
   Evidence: [n]

## Acceptance

- [ ] `command` exits 0 — <specific expected output>
- [ ] Rendered at 1440px and 390px — no overflow, aligned, readable
- [ ] No console errors or failed network requests

## Risks

| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| | | | |

## Rollback

- <exact step to undo each irreversible change>
- <backup or feature flag in place before the risky task>

## Out of scope

- <deferred item; see spec backlog>

## Assumptions

- <assumption> — cost if wrong: <cost>

## Provenance

- Skills used: <list>
- Verification gate: `python research-planning/scripts/check_plan.py plan.md --spec spec.md --strict`
