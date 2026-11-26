# Environment adapters

| Environment | Subagents | Persistence | Notes |
|---|---|---|---|
| Claude Code | Task/subagent tool: parallel, max ~3 concurrent | filesystem | full pipeline; use `scripts/` directly |
| claude.ai (code execution on) | none: run tasks sequentially | `/mnt/user-data/outputs` | save report there and present it; scripts run in container |
| Claude Cowork / desktop agents | maybe | filesystem | as Claude Code |
| OpenAI Codex / OpenCode / Cursor / Gemini CLI | use native parallel agent feature if any | filesystem | same files; swap tool names (search, fetch); in OpenCode a primary `RESEARCH` agent loads this skill directly |
| No filesystem | none | inline | keep a compact registry table in the reply; skip validator, do manual checklist |

All filesystem environments now write `run.json` (budget, queries, conflicts) beside
`sources.json`. Degraded runs must still log queries and reads; a compact inline
registry needs the same honesty, just in the reply instead of on disk.
Degraded mode (no subagents): execute the task board yourself, writing each note to disk before starting the next; discard raw results after each note; be stricter about budget per task.
No page fetch: SCAN-only; register sources without `--fetched`, validate with `--allow-unfetched`, cap confidence at Medium, state it in Limitations.
No web search: stop and tell the user; do not answer from memory as "research".

## Long reports / continuation
- Write section by section to disk (never one giant message). After each section, append to `progress.md`: sections done, next section, outline path.
- If context is tight, spawn/continue in a fresh context with: outline, `sources.json`, `progress.md`, last 2 sections for style. Never re-research what is in notes.
- Hard cap per generation chunk ~2-3k words.

## Output locations
Workdir `research/<slug>_<YYYY-MM-DD>/` containing: `sources.json`, `notes/`, `outline.md`, `report.md`, optional `report.html|pdf`. In claude.ai, copy `report.md` to `/mnt/user-data/outputs/` and present it.

## Optional integrations (use if present, never required)
`last30days` skill (community signal) · multi-provider search CLIs/MCPs (Brave, Exa, Serper, Jina, Firecrawl) as primary with built-in search as fallback · OpenAI Deep Research API / Perplexity Deep Research as extra *sources to cross-check*, never as unverified truth · fact-checker / pdf / docx / pptx skills for packaging.
