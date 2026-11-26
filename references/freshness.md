# Freshness and half-lives

A number that was true two years ago can be a false statement today. Freshness is
a property of the claim, not of the source's URL. `sources.py` uses a topic
half-life to flag cited sources whose date is older than the topic moves.

## Half-life by topic (`init --topic`)

| Topic | Half-life | Use for |
|---|---|---|
| `ai` | 180 days | models, benchmarks, tooling, vendors, funding |
| `crypto` | 120 days | protocols, tokens, exchanges, regulation in flux |
| `security` | 180 days | CVEs, threat actors, tooling, breach reports |
| `markets` | 180 days | prices, share, rankings, quarterly performance |
| `software` | 365 days | APIs, versions, libraries, platform limits |
| `hardware` | 365 days | devices, chips, specs, availability |
| `finance` | 365 days | rates, filings, business models, macro series |
| `law` | 730 days | statutes, case law, regulators (check amendments) |
| `medicine` | 1095 days | clinical evidence; guidelines move slower than trials |
| `science` | 1825 days | established results; foundational papers exempt |
| `general` | 540 days | default when the topic does not fit |

## Rules

- Record the real source date (`YYYY`, `YYYY-MM`, or `YYYY-MM-DD`). `n.d.` is allowed
  but is listed as undated and cannot support a fast-moving number.
- Mark a source `--foundational` when age is a feature: a standard, a seminal paper,
  a law that has not been amended, a definition. Foundational sources are exempt.
- A stale source may still be used for history or for a claim explicitly framed as
  historical. It may not silently support a current number.
- If more than 30% of cited sources are stale for the topic, the validator fails in
  `--strict` mode. That usually means the search stopped too early or the topic was
  misclassified. Fix the evidence, do not relabel the topic to pass.
- Fast-moving claims (AI capability, prices, versions, security posture) should rest
  on the newest primary source available, with its date stated in the sentence.
- The Recency lens (`references/modes.md`) is about *what changed*; this file is
  about *whether the evidence still holds*.

## Validator behaviour

`validate_report.py` reads `run.json` (`topic`, `as_of`) and every approved source
date. It computes `stale = source age > half-life` for cited sources, excluding
foundational and undated ones. Over 30% stale is a warning by default and a failure
under `--strict`. The `stats` command prints the same set as `freshness.stale`.
