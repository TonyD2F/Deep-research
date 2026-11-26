---
name: research-planning
description: Turns validated research into a decision memo, spec, and stress-tested implementation plan. Use in Research mode after ultimate-deep-research, or whenever a research report, investigation, comparison, or due-diligence result must become a decision and an actionable plan. Also use when asked to "plan from the research", "decide and plan", "write a spec from these findings", "research then plan", or to upgrade a vague plan into one with acceptance checks and verification per task. Produces decision_memo.md, spec.md, plan.md, and a mechanical check that every task has a verification step. Does not implement the plan.
---

# Research → Planning

Research answers a question. This skill converts the answer into a decision and a
plan that Build can execute without re-litigating the research. It is the planning
half of Research mode.

## When to use

- A validated report exists and the next step is a decision, change, or build.
- The user asks to plan, spec, design, or decide based on findings.
- A plan is vague and needs evidence, acceptance checks, and verification steps.

If no validated research exists, load `ultimate-deep-research` first and run it in
Lite (free/limited plans) or Standard. Do not plan from memory.

## Non-negotiables

1. **Evidence before options.** Every option names its sources. Findings come from
   the report or `handoff.json`, not from recall.
2. **Judgement is labelled.** A recommendation is judgement supported by evidence;
   write it as such. No numbers that are not in the evidence.
3. **One decision per memo.** If there are two decisions, write two memos.
4. **Acceptance checks are pass/fail.** A command, a test, a real request, or a
   rendered screen — not "works well" or "looks better".
5. **Every task has a verification step.** `check_plan.py` refuses plans without one.
6. **Record what was rejected** and why. A plan without alternatives hides assumptions.
7. **Stop at the handoff.** Research mode produces the plan; it does not implement it.
8. **Assumptions carry a cost.** For each assumption, say what it would cost if wrong.

## Skill chain (load in this order, skip when unavailable)

| Step | Skill | Purpose |
|---|---|---|
| 1 | `ultimate-deep-research` | validated evidence, `report.md`, `handoff.json` |
| 2 | `spec-driven-development` | capability map, goals/non-goals, V1 vs backlog |
| 3 | `plan-optimizer` | stress-test the decision and plan structure |
| 4 | `grilling` or `doubt-driven-development` | adversarial pass (mandatory for high-stakes, irreversible, or security-sensitive work) |
| 5 | `writing-plans`, fallback `planning-and-task-breakdown` | ordered tasks with exact files and verification |
| 6 | `source-driven-development` | when a task depends on a library/API whose current docs must be checked |

Do not load every skill for every task. Steps 3-6 are conditional on the decision's
size and risk; say which you used and why in the plan's Provenance section.

## Pipeline

### R0 Intake
- Read the validated report. Read `handoff.json` if present.
- Confirm the question, `AS_OF`, mode, confidence, open conflicts, and open questions.
- If the report failed validation, go back to research. Never plan on a failed gate.
- State the planning constraints in one line (scope, platform, deadline, budget).

### R1 Decision memo
- Write `decision_memo.md` from `templates/decision_memo.md`: question, direct answer,
  evidence map, options with costs and evidence, recommendation, what would change
  the answer, risks, open questions, handoff pointer.
- Options must be genuinely different, not variants of the same choice.
- Use `plan-optimizer` here if the decision is loose or vague.

### R2 Spec
- Write `spec.md` from `templates/spec.md`: problem, goals, non-goals, anti-goals,
  constraints, capability map, acceptance checks, out-of-scope/backlog, assumptions.
- Split a requirement spanning several independently testable capabilities into a
  capability map before specifying each one.
- High-stakes decisions go through `grilling` or `doubt-driven-development` before
  the spec is locked.

### R3 Adversarial pass
- Attack the decision with: what evidence would falsify it, who disagrees, what is
  unstated, what breaks at scale, what is irreversible, what the shortest path to
  regret looks like.
- Record real findings in the memo. If none, record the disconfirming questions asked.
- Never invent objections to fill a template.

### R4 Plan
- Write `plan.md` from `templates/plan.md`. Each task: objective, exact files,
  dependencies, verification command, evidence link, rollback.
- Order tasks so each ends in a runnable check. Keep tests and typecheck green as
  you go. Prefer thin, verifiable slices.
- If a task's verification is unknown, the task is not planned — state the open
  question instead of writing "verify manually" and moving on.
- For library/API work, verify current docs with `source-driven-development` before
  writing code-shaped steps.

### R5 Mechanical gate + handoff
- Run `python scripts/check_plan.py <plan.md> [--spec <spec.md>] [--research <report.md>] [--strict]`.
- Fix until it exits 0. Max 2 fix cycles; if it still fails, deliver with a visible
  "Known issues" note.
- Final reply: decision in one line, paths to memo/spec/plan, top three risks, and
  the exact command to run the gate. Tell the user to switch to Build to implement.

## Artifacts

```
research/<slug>_<AS_OF>/
  report.md          # from ultimate-deep-research
  handoff.json       # from sources.py handoff
  decision_memo.md   # this skill
  spec.md            # this skill
  plan.md            # this skill
```

## Failure modes

- Planning from memory because the report felt sufficient → no evidence trail.
- A plan whose tasks say "implement X" with no verify step → `check_plan.py` fails.
- Silently dropping an open conflict from the memo → the decision rests on a dispute.
- Turning research into implementation because the mode allows edits → stop at R5.
- Over-spawning subagents for a one-file decision → decide yourself.
