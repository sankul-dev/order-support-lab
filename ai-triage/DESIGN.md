# AI Log Triage for Order Support Lab — Design (draft v0.3)

Status: draft v0.3, 2026-12-09. **Zero-cost rule: nothing in this project needs a paid service.**

v0.1 used a paid API; v0.2 free LLMs with local Ollama default; v0.3 makes the Groq
free tier the default because the laptop has only ~5 GB free disk. Items marked **GUESS** are assumptions, because
only the README and 11 backend Java files of `order-support-lab` were uploaded
(no `scripts/`, `sample-logs/`, `monitoring/`, `support/`, services or frontend).

## 1. Problem
Today an L2 engineer finds an incident by watching Grafana, then runs
`log_check.sh` / `log_analyzer.py`, follows request IDs, picks a runbook and
writes the ticket by hand. The goal is to automate the first 10 minutes:

1. **Detect** abnormal windows from the logs (and later from Prometheus).
2. **Explain** each one: group the errors, pull sample request traces.
3. **Triage** with an LLM: category, priority, impact, evidence, runbook, next steps,
   escalation, as a structured ticket draft.

It must work offline (rules only) and be measurable (precision, recall,
time-to-detect, classification accuracy), so it is a real ML/AI project and
not just "call an API".

## 2. Architecture

```
order-service.log ─► parser ─► 1-min feature buckets ─► anomaly detector ─► incidents
                       │                                (robust z-score;      │
                       │                                 Isolation Forest     ▼
                       └──────── request-ID traces ───► evidence pack builder (JSON, small)
                                                                   │
                                     rules classifier ◄────────────┤ (offline / baseline)
                                     free LLM (JSON schema)    ◄──┘ (--llm)
                                     Groq free (default) | Gemini free | Ollama local
                                                                   ▼
                                     TriageReport → console / JSON / (later) Grafana annotation, ticket
```

| Module | Job |
|---|---|
| `parser.py` | Parses the README's log format; attaches stack-trace lines to the previous event |
| `features.py` | Per-minute: requests, error rate (5xx + 401), p95 latency, 5xx count, 401 count, WARN/ERROR count |
| `signatures.py` | Masks IDs/numbers so 500 similar lines become one template with a count (Drain-style idea) |
| `detector.py` | Rolling robust z-score (median/MAD over the previous 30 min) with absolute floors; merges nearby minutes into incidents. Optional Isolation Forest for comparison |
| `context.py` | Evidence pack: feature normal vs during, top 8 signatures, up to 3 full request traces |
| `catalog.py` | Fault classes → runbook and priority |
| `rules.py` | Keyword/feature rules. Baseline and no-key fallback |
| `llm.py` | Free LLM call (Groq free tier by default; Gemini free tier or local Ollama optional) checked against a Pydantic schema (`TriageReport`); retry once, then fall back to rules |
| `cli.py` | `python -m ai_triage.cli <logfile> [--llm] [--json out.json]` |
| `eval/` | Synthetic labelled log generator + evaluator |

### Why these choices
- **Robust z-score, not a trained model, as the default.** One day of logs is too
  little to train on; median/MAD is not thrown off by the incident itself; and
  every alert says *which* metric moved and by how much.
- **The LLM only sees a small evidence pack**, never the raw log. This keeps cost
  per incident low, keeps personal data (user names) mostly out of the prompt,
  and makes the result reproducible.
- **Fault-toggle lines are hidden from the LLM** (`include_toggles=False`). They give
  the answer away; real production has no such line. A test enforces this.
- **Free LLMs only, nothing to download.** Default is the **Groq free tier**
  (`openai/gpt-oss-20b`, no credit card, works on the laptop or in GitHub Codespaces).
  Alternative: **Gemini AI Studio** free tier (`gemini-3.8-flash`). Optional offline
  mode: **Ollama** with a small model (`llama3.2:3b`, ~2 GB) only if disk space allows.
  Model names change often: override with `TRIAGE_MODEL`. Free tiers have rate limits
  (Groq ~30 requests/min on 2026-12-07, with reports of tighter limits from
  2026-12-14); we make one call per incident, so this does not matter.
  Trade-off: with Groq/Gemini the evidence pack (not the raw log) leaves the laptop.
  Fine for this lab's fake data; for real company logs, use Ollama or mask user names.
- **Schema-checked output.** Ollama gets the JSON schema in its `format` field (the model
  is forced to follow it). Groq/Gemini get JSON mode plus the schema in the prompt.
  Every reply is validated with Pydantic; one retry; then rules, so the tool never breaks.
- **No SDKs**: HTTP via Python's standard library, so nothing extra to install.

## 3. Output (TriageReport)
`category, confidence, priority, title, impact, evidence[], probable_cause,
next_steps[], runbook, escalate_to` — maps directly onto the lab's incident
report and escalation templates (**GUESS**: field names in
`support/templates/` not seen yet).

## 4. Fault catalogue
| Fault | Signal | Runbook | Priority |
|---|---|---|---|
| SLOW_ORDERS | p95 ↑, `slow_query` | RB-02 | P3 **GUESS** |
| PAYMENT_GATEWAY | 502 on `/pay`, `payment_failed` | RB-03 | P2 (README) |
| SHORT_SESSION | 401 `token_expired` | RB-04 | P3 **GUESS** |
| DB_ERROR | 500 + stack trace | RB-05 | P2 **GUESS** |
| UNKNOWN | none of the above | RB-01 **GUESS** | P3 **GUESS** |

**GUESS:** log event names for slow/session/DB faults (`slow_query`,
`token_rejected reason=token_expired`, `order_lookup_failed` + stack trace) are
inferred from the README. Check against the real `sample-logs/order-service.log`.

## 5. Evaluation
`eval/synth_logs.py` makes 6 hours of traffic (~20 req/min, plus 2% normal card
declines as noise) with the 4 faults injected at known times.
`eval/evaluate.py` reports precision, recall, minutes-to-detect and accuracy.

Current result (rules baseline, synthetic data): 4/4 found, 0 false alarms,
detected in the first minute, 4/4 classified correctly. **This is too easy** —
the synthetic faults are clean. Real value shows on harder cases (next section).

## 5b. First real run (2026-12-09, laptop, Groq free tier, openai/gpt-oss-20b)
Rules and Groq both: 4/4 detected, 0 false alarms, 4/4 categories right. Groq agreed on
every category and priority, and added escalation targets (dev_team, payment_provider,
dba), quoted request IDs, before/during numbers (p95 318 ms → 3656 ms) and 4–6 read-only
next steps. ~2,300 tokens per incident; the free tier (8,000 tokens/min) fits ~3 incidents
a minute, so the client now waits on HTTP 429. Honest takeaway: on clean faults the LLM
adds a better ticket write-up, not accuracy. A harder test set is needed to show more.

## 5c. Harder eval v2 (2026-12-09): `eval/hard_scenarios.py`, `eval/hard_eval.py`
8 messy scenarios, one log each: overlapping faults, slow 45-min ramp-up, partial (15%)
payment outage, a **new** fault (disk full), two **look-alikes** (login brute force looks
like session expiry; card-decline spike looks like a gateway problem), DB pool
exhaustion, and a noisy day with **no** incident.

Rules baseline: **6/8 correct, 0 false alarms** (`results/hard_rules_only.md`). Rules
are fooled by the new fault (says DB_ERROR) and the brute force (says SHORT_SESSION),
and name only one of two overlapping faults. Ramp-up is caught 10 min after it starts.
The first v2 run found 4 false alarms from single random 500s; fixed in the detector
(a lone minute needs ≥3 failed requests). 
**Rules vs Groq (openai/gpt-oss-20b, free tier), run 2026-12-09 on the laptop:**
rules **6/8**, Groq **7/8**, both 0 false alarms (`results/hard_rules_vs_groq.md`).
- Groq fixed both cases the rules got wrong: new disk-full fault → UNKNOWN (rules: DB_ERROR),
  login brute force → UNKNOWN (rules: SHORT_SESSION). It did not force unknown problems
  into a known box.
- Groq got one wrong that the rules got right: card-decline spike → PAYMENT_GATEWAY
  (should be UNKNOWN; 402 declines are bank-side, gateway healthy).
- Both named only one of two overlapping faults (s1).
- About 1–19 s per incident (free-tier waits included).
Next: add one prompt line separating 402 declines from 502 gateway errors, and let the
report list a secondary category for overlaps; re-run.

## 6. Next steps (in order)
1. Upload `sample-logs/`, `scripts/log_analyzer.py`, `support/` (runbooks, SLA matrix,
   templates) and the service classes → replace every GUESS, re-run eval on the real day of logs.
2. ~~Harder eval set~~ done (5c). Next: run the LLM column, then let the LLM also say
   "not an incident" to cut false alarms.
3. Get a free Groq key, run `python -m eval.evaluate ... --llm`; record accuracy and
   seconds per incident vs rules. Then compare Groq vs Gemini (and a small local model
   if disk allows) — a nice results table for the write-up.
4. **Metrics mode**: read the same features from Prometheus
   (`http_server_requests_seconds_*`, Hikari pool metrics — **GUESS** on names until
   `monitoring/prometheus.yml` is seen) via `/api/v1/query_range`.
5. Integration (needs changes to existing files — will ask first): a `docker-compose`
   service that tails `./logs/order-service.log`, posts Grafana annotations, and an
   "AI triage" panel or a `/api/admin/triage` view in the React app.
6. Write-up: this is a good M.Tech mini-project / resume line
   ("LLM-assisted incident triage, robust anomaly detection, evaluated on labelled faults").

## 7. Risks
- LLM can sound sure while wrong → evidence must be quoted from the pack; low
  confidence → UNKNOWN; a human still approves every ticket.
- Prompt injection via log text (a user name or product field containing
  instructions) → evidence pack is passed as JSON data and the system prompt says
  to treat it as evidence only. Worth a red-team test.
- Cost: zero. Groq/Gemini free tiers need no card; one call per incident stays far
  inside their limits. If a key is missing or the limit is hit, rules take over.
- Free/small models can be weaker than big paid ones → that is why the schema check,
  retry, rules fallback and the eval exist. Measure, don't assume.
