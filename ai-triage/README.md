# AI Log Triage for Order Support Lab

> Finds incidents in an order service's logs and drafts the L2 support ticket with a free LLM.
> On 8 messy test incidents the LLM version scored **7/8 vs 6/8** for a rule baseline, with **0 false alarms**, at **₹0 cost**.

![tests](https://github.com/sankul-dev/order-support-lab/actions/workflows/ai-triage-tests.yml/badge.svg) ![python](https://img.shields.io/badge/python-3.12-blue) ![cost](https://img.shields.io/badge/cost-%E2%82%B90-brightgreen) ![license](https://img.shields.io/badge/license-MIT-green)

Part of [order-support-lab](../README.md) (React + Spring Boot + PostgreSQL + Prometheus/Grafana).
It automates the first 10 minutes of an incident: **detect → explain → triage**.

## Results

**v2 eval: 8 hard scenarios** (`eval/hard_scenarios.py`), Groq free tier, `openai/gpt-oss-20b`, 9 Dec 2026.

| Scenario | Expected | Rules | LLM |
|---|---|---|---|
| Two faults at once (payment 502s + slow list) | either | ✅ (names one) | ✅ (names one) |
| Latency creeps up over 45 min | SLOW_ORDERS | ✅ | ✅ |
| Only 15% of payments fail (partial outage) | PAYMENT_GATEWAY | ✅ | ✅ |
| **New fault**: disk full, 500 IOException | UNKNOWN | ❌ DB_ERROR | ✅ |
| **Look-alike**: failed-login burst (401) | UNKNOWN | ❌ SHORT_SESSION | ✅ |
| **Look-alike**: card-decline spike (402) | UNKNOWN | ✅ | ❌ PAYMENT_GATEWAY |
| DB connection pool exhausted | DB_ERROR | ✅ | ✅ |
| Noisy day, no incident | no alert | ✅ | ✅ |
| **Total** | | **6/8**, 0 false alarms | **7/8**, 0 false alarms |

- The LLM's win: it says "this is new" instead of forcing an unknown problem into the wrong runbook.
- Its miss: it confused bank-side card declines (402) with a gateway outage (502).
- v1 eval (4 clean faults, `eval/synth_logs.py`): both 4/4. Clean faults don't separate them; the LLM adds a better ticket (escalation target, quoted request IDs, before/after numbers such as p95 318 ms → 3656 ms).
- Full table: [`results/hard_rules_vs_groq.md`](results/hard_rules_vs_groq.md).

## How it works

```mermaid
flowchart LR
  L[order-service.log] --> P[parser]
  P --> F[1-min features<br/>error rate, p95, 5xx, 401]
  F --> D[robust z-score detector<br/>median / MAD]
  D --> E[evidence pack<br/>top error templates + request traces]
  E --> R[rules baseline]
  E --> G[free LLM, JSON schema<br/>Groq / Gemini / Ollama]
  G -->|invalid or no answer| R
  R --> T[ticket draft]
  G --> T
```

- **Robust z-score, not a trained model.** One day of logs is too little to train on; median/MAD isn't thrown off by the incident itself, and each alert says which metric moved and by how much. A lone minute needs ≥3 failed requests (fixed 4 false alarms found by the eval).
- **The LLM sees a small evidence pack, never the raw log**: about 2,300 tokens per incident, and less data leaves the machine.
- **Schema-checked output** (Pydantic), one retry, then automatic fallback to rules, so the tool never breaks on a bad answer, a missing key or a rate limit.
- **Fair test**: the lab's "fault switched on" log lines are hidden from the LLM, since real systems don't have them.
- **Zero cost**: Groq free tier (no card), Python standard library for HTTP, no SDK.

## Tech stack

Python 3.12 · Pydantic · pytest · Groq API (free tier, OpenAI-compatible) · optional Gemini / Ollama · GitHub Actions

## Run it

```bash
pip install -r requirements.txt
python -m pytest tests -q                                   # 9 tests, no key needed

python eval/synth_logs.py --out synthetic.log --labels labels.json
python -m ai_triage.cli synthetic.log                       # rules only, no key
export GROQ_API_KEY=...                                     # free: console.groq.com
python -m ai_triage.cli synthetic.log --llm --json triage.json
```
Windows: `powershell -ExecutionPolicy Bypass -File .\run_hard_eval.ps1` runs the whole v2 eval and asks for the key (hidden, never saved).

## Project structure

```
ai_triage/   parser, features, detector, signatures, context (evidence pack), rules, llm, cli
eval/        synthetic logs (v1), hard scenarios + scorer (v2)
results/     measured results tables
tests/       9 tests (HTTP mocked, no key needed)
DESIGN.md    design decisions, assumptions, risks
```

## What I learned / next

- Clean test data flatters every method; the v2 scenarios exposed both the rules' blind spot (new faults) and the detector's false alarms.
- Free-tier engineering: Groq's firewall rejects Python's default User-Agent, and the 8,000 tokens/min limit needs retry-after handling.
- Next: teach the prompt 402 vs 502, report a secondary category for overlapping faults, read metrics from Prometheus, and post Grafana annotations.
