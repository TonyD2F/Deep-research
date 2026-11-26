# Planning chain reference

Research mode is a relay, not one giant prompt. Each handoff has an artifact and a gate.

```
question
  → ultimate-deep-research  → report.md + handoff.json  → validate_report.py --strict
  → research-planning       → decision_memo.md          → decision has evidence + alternatives
  → spec-driven-development → spec.md                   → capabilities + acceptance checks
  → plan-optimizer/grilling → stress-tested decisions   → real objections, recorded
  → writing-plans           → plan.md                   → tasks with Verify: commands
  → check_plan.py --strict → PASS                       → switch to Build to implement
```

## What each step may change

- **Research** may change the question and the evidence, never the plan.
- **Decision memo** may change the recommendation, never the evidence.
- **Spec** may change scope, never the decision without a new memo.
- **Plan** may change task order and decomposition, never the acceptance checks
  without going back to the spec.

## Skill selection by risk

| Situation | Add |
|---|---|
| Vague idea or many possible scopes | `plan-optimizer`, then `brainstorming` if the goal itself is unclear |
| High-stakes, irreversible, security-sensitive | `grilling` or `doubt-driven-development` |
| New feature with unclear requirements | `spec-driven-development` |
| Library/API-dependent tasks | `source-driven-development` (check current docs before code-shaped steps) |
| Large change across many files | `writing-plans`, `incremental-implementation` |
| Small change, one file | skip the chain: decide, act, run the relevant check |

## Gate failure protocol

`check_plan.py` failing means the plan is not done. Fix the plan, not the gate.
Two fix cycles; then deliver the plan with "Known issues" listed. A plan with an
unverifiable task is worse than no plan because it invites confident execution.
