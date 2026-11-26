# Quality gates & review

## Per-stage gates
- P0: date retrieved; mode and topic stated; capabilities known; `sources.py init` created `run.json` with caps.
- P2: each task note has Sources, Findings (<=10), Gaps; every source has type/access/date; every search was recorded with `sources.py query` before running.
- P3: `sources.py stats` passes (read-share, domains, tiers, freshness); high-impact claims have >=2 independent sources; disagreements are in the conflict ledger.
- P5: every factual sentence has [n]; no placeholders; confidence per section; limitations section; open conflicts disclosed.
- P6: real issues found and addressed or disclosed (or disconfirming searches listed); loop-back done if critical gaps.
- P7: claim ledger meets mode minimum with no surviving `unsupported`; `verify-anchors` and `budget` exit 0; `validate_report.py --strict` exit 0.
- P8: `handoff.json` written; if the work implies a change, the decision memo and plan follow via `research-planning`.

## Machine-enforced gates (v3)

`run.json` is the single source of truth for the v3 limits. Default checks are
backward compatible; `--strict` makes the run-manifest checks fail the validator.

| Check | Command | Default | Strict |
|---|---|---|---|
| Sources / domains / read share | `sources.py stats` | fail | fail |
| Budget: searches and reads | `sources.py budget`, `validate_report.py` | warn | fail |
| Query log minimum (Q2/L4/S8/D12/U18) | `validate_report.py` | warn | fail |
| Exact repeated query | `sources.py query` | refuse | refuse |
| Anchor / snapshot integrity | `sources.py verify-anchors`, validator | fail | fail |
| Claim ledger minimum | `validate_report.py` | fail | fail |
| Open conflicts disclosed | `validate_report.py` | warn | fail |
| Stale citation share >30% | `validate_report.py` | warn | fail |
| Community+low citation share >40% | `validate_report.py` | warn | fail |

## Red-team personas (Deep/UltraDeep: run each; Standard/Lite: run first two)
1. Skeptical Practitioner: "What would someone who does this daily say is wrong or missing?"
2. Adversarial Reviewer: "Steelman the opposite conclusion. What evidence supports it? Did we search for it?"
3. Implementation Engineer: "Could I act on this tomorrow? What's ambiguous, unquantified, or untested?"
4. Staleness Auditor: "Which claims rest on sources older than the topic's half-life?"
5. Single-Source Hunter: "Which load-bearing claims have one source, or sources that share an origin?"
Output per persona: issue, severity (critical/high/med), affected section, fix. Merge into Key Controversies / Limitations.

## Completeness checklist
- Does the first paragraph answer the actual question?
- Are all sub-questions covered or listed as gaps?
- Were opposing views searched for (not just those that agree)?
- Numbers: units, dates, definitions consistent?
- Are recommendations traceable to evidence and labelled as judgment?
- Would a domain expert find a glaring omission?
- Any claim the reader could be harmed by if wrong (medical, legal, financial, safety)? Raise confidence bar and add caveat; do not give individualized advice.

## Report anatomy limits
Exec summary 150-350 words · findings sections 300-1500 words · ≥80% prose · tables for comparisons/data · bibliography complete with URL + date, no placeholders.
