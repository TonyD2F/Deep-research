# Quality gates & review

## Per-stage gates
- P0: date retrieved; mode stated; capabilities known.
- P2: each task note has Sources, Findings (<=10), Gaps; every source has type/access/date.
- P3: `sources.py stats` passes (incl. read-share); high-impact claims have >=2 independent sources.
- P5: every factual sentence has [n]; no placeholders; confidence per section; limitations section.
- P6: real issues found and addressed or disclosed (or disconfirming searches listed); loop-back done if critical gaps.
- P7: claim ledger meets mode minimum with no surviving `unsupported`; `validate_report.py` exit 0.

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
