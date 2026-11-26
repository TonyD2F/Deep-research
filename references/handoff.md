# Handoff: research → decision → spec → plan

The research run ends with a validated report. If the question implies a decision,
change, or build, do not improvise the next step in the same run. Produce a handoff
packet and let the `research-planning` skill do the planning.

## What the handoff contains

`sources.py handoff` writes `handoff.json` next to the report:

| Field | Meaning |
|---|---|
| `question` | the decision question in one sentence |
| `as_of`, `mode`, `topic` | run context |
| `report` | path to the validated report |
| `sources` | approved count, domains, read share, tier mix |
| `claims` | supported / partial / unsupported counts |
| `conflicts` | open conflicts with claim, counter-claim, sources |
| `conflicts_disclosed` | whether the report actually mentions the open conflicts |
| `freshness` | half-life, stale ids, undated ids |
| `open_questions` | what the research could not settle |
| `budget` | searches and reads used against their caps |

The packet is evidence, not a summary. The planning skill reads the report for
detail and the packet for gates.

## What the planning phase must produce

1. `decision_memo.md` — question, answer, confidence, evidence map, options with
   trade-offs, recommendation, what would change the answer, open questions.
2. `spec.md` — goals, non-goals, constraints, capability map, acceptance checks.
3. `plan.md` — ordered tasks, file ownership, dependencies, a verification command
   per task, risks, rollback, and the evidence link for each non-obvious choice.

Templates live in `templates/decision_memo.md` and in the `research-planning` skill.

## Gates before Build

- The report passed `validate_report.py --strict`.
- No open conflict is undisclosed.
- Every option in the memo names its evidence and its main risk.
- Every acceptance check is a pass/fail command or a rendered screen, not an opinion.
- Every task has a verification step. A task without one is not planned yet.
- Assumptions are labelled as assumptions, with the cost of being wrong.

## What does not belong in the handoff

- New research questions invented to fill a gap (send them back to P2 with a delta
  query, or list them as open questions).
- Implementation work. Research mode stops at the plan; Build executes it.
- A recommendation whose evidence is missing, softened with confident prose.
