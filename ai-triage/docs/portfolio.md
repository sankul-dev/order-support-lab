# Resume and LinkedIn text for AI Log Triage

All numbers are measured (9 Dec 2026). Don't round them up.

## Resume bullets (pick 1-2)

- Built an LLM-assisted incident triage layer for a Spring Boot order service: robust z-score anomaly detection on logs plus schema-validated LLM ticket drafts; beat a rule baseline **7/8 vs 6/8** on hard incident scenarios with **0 false alarms**, at **₹0** cost (Groq free tier).
- Designed an 8-scenario evaluation (overlapping faults, slow ramp-up, unseen fault, look-alikes, no-incident noise) that exposed and fixed 4 detector false alarms and showed where the LLM helps (unseen faults) and where it fails (402 vs 502).
- Engineered for free-tier limits: evidence packs of ~2.3k tokens per incident, retry-after handling for 8k tokens/min, automatic rule fallback; 9 pytest tests with mocked HTTP in GitHub Actions.

## Interview one-liner

"I wanted to know whether an LLM actually helps L2 support, so I built a test it could fail. On clean faults it added nothing over rules. On new and look-alike faults it won 7 to 6, and the one it lost taught me to put domain rules like 402 vs 502 in the prompt."

## LinkedIn post draft

I built an AI that reads application logs and writes the support ticket. Then I tried to break it.

The setup: a small order app (React + Spring Boot + PostgreSQL, monitored with Prometheus/Grafana) where I can switch faults on: slow queries, payment gateway timeouts, expired sessions, DB errors.

The AI layer:
1) finds unusual minutes in the logs (robust z-score, no training data needed)
2) groups the errors and pulls real request traces as evidence
3) asks a free LLM (Groq, ₹0) for a ticket: category, priority, runbook, escalation, next steps

First test: 4 clean incidents. Rules 4/4, LLM 4/4. Looked great, proved nothing.

So I wrote 8 messy ones: two faults at once, a slow 45-minute build-up, a fault the system had never seen (disk full), look-alikes (a login brute force looks like session expiry), and a noisy day with no incident at all.

Result: rules 6/8, LLM 7/8, zero false alarms for both.
✅ The LLM said "this is new" for disk full and the brute force, where rules forced them into the wrong runbook.
❌ It mistook bank-side card declines (HTTP 402) for a gateway outage (502).

Lessons:
• Clean test data flatters every method. Build the test that can fail.
• The LLM is best at "this doesn't fit any known box", which is exactly where rules are weakest.
• Free tiers are real engineering constraints: token-per-minute limits, retries, fallbacks.

Code and results: [link to repo]

#MTech #AIandDataScience #LLM #SRE #ApplicationSupport #Python #MachineLearning
