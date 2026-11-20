# v2
- validator: fails on cited-but-unread sources; claim ledger minimums per mode; unsupported claims must be removed; uncited-number tolerance 35% -> 10%; [unverified] capped at 20% of numeric sentences; word counts are stub floors only (no padding incentive)
- sources.py: `fetched`, `claim` commands; read-share gate; `lite` mode; source-count gates lowered (std 12->10, deep 20->16, ultra 30->24)
- SKILL.md: Lite mode (free-plan default) + hard tool-call caps; counter-review = real issues or disconfirming searches (no >=3 quota); fix cycles 3->2; P7 rewritten around claim verification
- tests: 15 -> 23 (incl. regression: fabricated claim on unread URLs now FAILS)
