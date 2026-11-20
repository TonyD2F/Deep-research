# Lineage: what came from where

| Upstream | URL | Taken | Improved here |
|---|---|---|---|
| 199-biotechnologies/claude-deep-research-skill (1.1k★) | https://github.com/199-biotechnologies/claude-deep-research-skill | Step-0 date check, 4 depth modes, parallel retrieval, critique loop-back, multi-persona red team, disk-persisted citations, validate→fix loop, progressive/continuation assembly | Registry + validator are dependency-free and tested; personas expanded (Staleness, Single-Source); loop-back capped; prompt-injection rule |
| daymade/claude-code-skills deep-research (1.3k★) | https://github.com/daymade/claude-code-skills/tree/main/deep-research | Lead+subagent architecture, source type/accessibility governance, AS_OF freshness, circular-verification ban, mandatory counter-review (≥3 issues), enterprise six-dimension mode, source-share gates | Gates parameterized per mode and enforced by script; enterprise folded in as a lens |
| mvanhorn/last30days-skill (64.5k★) | https://github.com/mvanhorn/last30days-skill | Community/engagement-weighted multi-platform signal, pre-research entity resolution, cross-source clustering, discovery mode, watchlist deltas | Community signal always labelled `community` and paired with primary source |
| Weizhena/Deep-Research-skills | https://github.com/Weizhena/Deep-Research-skills | Outline-then-deep two-phase, items×fields, human-in-the-loop checkpoint, per-item parallel agents, JSON→report | Checkpoint only when it changes the work; `unknown` over guessing |
| Anthropic multi-agent research system | https://www.anthropic.com/engineering/multi-agent-research-system | Orchestrator-worker, effort scaling rules, detailed subagent briefs with boundaries, breadth-first decomposition, tools-over-prompts discipline | Brief template + budgets baked in |
| LangChain Open Deep Research / closedloop wrappers | https://smithery.ai/skills/closedloop-technologies/langchain-deep-research | Iterative search→reflect→gap-identify loop | Folded into loop-back |
| OpenAI Deep Research wrapper skill | https://smithery.ai/skills/closedloop-technologies/openai-deep-research | Using vendor deep-research APIs | Treated as a cross-check source, not truth |

Research date for this merge: 2026-10-17.

## v2 additions (evidence-grounded)
| Source | URL | Change |
|---|---|---|
| Rao, Wong, Callison-Burch 2026 (URL hallucination) | https://arxiv.org/abs/2604.03173 | `fetched` + anchor required to cite; unread sources fail validation |
| Onweller et al. 2026 (Cited but Not Verified) | https://www.emergentmind.com/papers/2605.06635 | claim ledger (`claims.json`); tool-call caps; modest source gates |
| Anthropic multi-agent research system | https://www.anthropic.com/news/multi-agent-research-system | CitationAgent-style claim pass; token-cost-aware Lite mode |
| LiveResearchBench 2025 | https://www.emergentmind.com/papers/2510.14240 | claim-to-source association as the quality target |
