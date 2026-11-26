# Execution checklist

- [x] Rewrite `sources.py` and `validate_report.py` for v3 ledgers, anchors, tiers, strict/JSON gates.
- [x] Add `research-planning` skill, templates, and `check_plan.py`.
- [x] Write v3 docs, changelog, flat skill copies, and `.skill` bundles.
- [x] Rebuild `.skill` bundles after the final `sources.py` edit.
- [x] Run `tests.test_skill`, `tests.test_v3`, and `research-planning.tests.test_check_plan`.
- [x] Run the end-to-end fixture ledger → validator → handoff → plan gate.
- [x] Install both skills into `~/.agents/skills/` and refresh `~/.agents/.skill-lock.json`.
- [x] Sync `/root/.config/opencode/skills-lock.json` and add the dated config README entry.
- [x] Confirm RESEARCH is discovered as a primary agent.
- [x] Commit and push both repos.
