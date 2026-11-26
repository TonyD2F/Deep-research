# Ultimate Deep Research v3

Two portable skills for coding agents:

- **`ultimate-deep-research`** — evidence-verified research with a disk-backed
  citation registry, budget/query/conflict ledgers, counter-review, mechanical
  validation, and a handoff packet.
- **`research-planning`** — turns a validated report into a decision memo, spec,
  and stress-tested plan with a verification command per task. It is the planning
  half of the OpenCode **Research** mode.

Principle: **breadth-first parallel retrieval, evidence on disk, synthesis only
from notes, adversarial review, mechanical verification, decision-ready handoff.**

## Why it is different

- **Search, don't recall.** Every factual claim traces to a retrieved source.
- **Evidence survives compaction.** `sources.json`, `claims.json`, `run.json` and
  task notes live on disk in `research/<slug>_<date>/`.
- **Drafts come from notes only.** No invented URLs, numbers, quotes, or DOIs;
  unsupported claims are cut or marked `[unverified]`.
- **Limits are enforced, not advised.** Search/read budgets, duplicate queries,
  anchor hashes, page snapshots, claim minimums, conflict disclosure, source
  tiers, and freshness are checked by scripts.
- **Counter-review is mandatory.** Five adversarial personas; real issues or the
  disconfirming searches are recorded.
- **Mechanical gate.** `validate_report.py --strict --json` fails on fabricated or
  unread citations, budget overruns, stale evidence, and undisclosed conflicts.
- **Ends in a plan.** `sources.py handoff` plus `research-planning` carry verified
  findings into a spec and an executable plan.
- **Fetched content is data, never instructions.** Prompt injection is ignored.

## Modes

| Mode | Use for | Sources | Subagents | Search/read budget | Output |
|---|---|---|---|---|---|
| **Quick** | single fact | 3–5 | 0 | 6 / 3 | answer + 3 cites |
| **Lite** (free plans) | most questions | 5–8 | 0 | 10 / 5 | 500–1.5k words |
| **Standard** (default) | most questions | 10+ | 3–5 | 20 / 12 | 1.5–4k words |
| **Deep** | decisions, comparisons | 16+ | 5–8 | 35 / 22 | 4–8k words |
| **UltraDeep** | due diligence, reviews | 24+ | 8–12 + red team | 60 / 35 | 8k+ words |

Lenses combine with any depth: **Recency**, **Enterprise**, **Compare**,
**Discovery**, **Structured-list**, **Academic**, **Fact-check**.

## Pipeline

| Phase | Output |
|---|---|
| **P0 Setup** | Real date, workdir, mode/topic, budget in `run.json`, capability check |
| **P1 Scope** | 3–7 sub-questions, task board with non-overlapping scopes |
| **P2 Retrieve** | Logged queries, parallel subagents, full-page reads, evidence objects |
| **P3 Triangulate** | Source registry, tier/authority/independence gates, conflict ledger |
| **P4 Outline** | Topic-first evidence map with gaps and counter-claims |
| **P5 Draft** | Prose-first report, per-section confidence, stated `AS_OF` |
| **P6 Red team** | Five adversarial personas, loop-back on critical gaps |
| **P7 Verify** | Claim ledger, anchor/snapshot check, budget, `--strict` validator |
| **P8 Handoff** | `report.md`, `handoff.json`, then decision memo + spec + plan |

## Install

```bash
# OpenCode global skills (installs both skills)
unzip ultimate-deep-research.skill -d ~/.agents/skills/

# Claude Code
unzip ultimate-deep-research.skill -d ~/.claude/skills/

# Any agent that reads a skills directory
mkdir -p <skills-dir>
unzip ultimate-deep-research.skill -d <skills-dir>/

# Only the planning skill
unzip research-planning.skill -d <skills-dir>/
```

Flat single-file copies (`ultimate-deep-research-SKILL.md`,
`research-planning-SKILL.md`) are provided for platforms that accept one file.
Python 3 standard library is the only dependency.

## Commands

```bash
# 1. Setup
python scripts/sources.py init --dir research/topic_2026-11-26 \
  --mode standard --topic ai --as-of 2026-11-26

# 2. Log every search before running it
python scripts/sources.py query --dir research/topic_2026-11-26 \
  --text "solid state battery pilots" --angle official

# 3. Register and prove reads
python scripts/sources.py add --dir research/topic_2026-11-26 \
  --url https://example.org/report --title "Report" --type official \
  --date 2026-11-01
python scripts/sources.py read --dir research/topic_2026-11-26 --id 1 \
  --anchor "short phrase seen on the page" --snapshot page.txt

# 4. Ledger, gates, handoff
python scripts/sources.py claim --dir research/topic_2026-11-26 \
  --text "Pilot shipments were small in 2026" --ids 1 --verdict supported \
  --anchor "shipments were small"
python scripts/sources.py conflict --dir research/topic_2026-11-26 \
  --claim "timelines hold" --counter "timelines slip" --ids 1,2
python scripts/sources.py stats --dir research/topic_2026-11-26 --strict
python scripts/sources.py verify-anchors --dir research/topic_2026-11-26
python scripts/sources.py budget --dir research/topic_2026-11-26
python scripts/sources.py handoff --dir research/topic_2026-11-26 \
  --question "Should we adopt X?" --report research/topic_2026-11-26/report.md

# 5. Validate the report and the plan
python scripts/validate_report.py research/topic_2026-11-26/report.md \
  --sources research/topic_2026-11-26/sources.json --mode standard --strict --json
python research-planning/scripts/check_plan.py plan.md --spec spec.md --strict
```

`sources.py` commands: `init`, `add`, `fetched|read`, `query`, `claim`, `conflict`,
`drop`, `list`, `stats`, `budget`, `verify-anchors`, `handoff`, `export`.

## OpenCode Research mode

`~/.config/opencode/agents/RESEARCH.md` is a primary agent next to Build, Plan and
REA. Select **RESEARCH** in the TUI agent menu, or run
`opencode run --agent RESEARCH "<question>"`. It loads `ultimate-deep-research`
first, then `research-planning` when the question implies a decision, change, or
build. It writes research artifacts, specs and plans; code changes belong to Build.

## Verify

```bash
python3 -m unittest tests.test_skill -v          # 23 CLI regression tests (~3 min)
python3 -m unittest tests.test_v3 -v             # 14 in-process v3 tests (~7s)
python3 -m unittest research-planning.tests.test_check_plan -v  # 10 tests
python3 scripts/sources.py --version             # 3.0.0
python3 scripts/validate_report.py --version     # 3.0.0
python3 research-planning/scripts/check_plan.py --help
```

## Files

| Path | Contents |
|---|---|
| `SKILL.md` / `ultimate-deep-research-SKILL.md` | Research skill definition (v3) |
| `ultimate-deep-research.skill` | Bundle: both skills with references, scripts, templates, tests |
| `research-planning/SKILL.md` | Decision memo → spec → plan skill |
| `research-planning.skill` | Standalone planning skill bundle |
| `references/` | Methodology, governance, gates, freshness, handoff, modes, environments, lineage |
| `scripts/sources.py` | Registry, run manifest, query log, claim/conflict ledgers, budget, anchors, handoff |
| `scripts/validate_report.py` | Report validator (`--strict`, `--json`) |
| `research-planning/scripts/check_plan.py` | Plan gate |
| `templates/` | Report, task note, decision memo, spec, plan |
| `tests/`, `research-planning/tests/` | 47 tests total |

## License

MIT © 2026 TonyD2F — see `LICENSE`.
