# Order Support Lab – L2 Application Support Practice Environment

A small but complete web application (**React + Java Spring Boot + PostgreSQL**) with **monitoring (Prometheus + Grafana)**, built to practise **L2 application support**. It includes on/off switches that break the app on purpose, so the full incident lifecycle can be practised: detect → triage → reproduce → contain → escalate → hand over → RCA.

The repository also contains the support side: **runbooks, an SLA/priority matrix, incident reports, escalation and shift-handover templates, read-only SQL validation queries, and Bash/Python log tools**.

```
 Browser (React)  ──/api──►  nginx  ──►  Java Spring Boot API  ──►  PostgreSQL
   DevTools:                               │  logs with request IDs ──► ./logs/order-service.log
   console + network                       │                                │
                                           └─ /actuator/prometheus          ├─ scripts/log_check.sh
                                                 │                          └─ scripts/log_analyzer.py → CSV (Excel / Power BI)
                                            Prometheus ──► Grafana dashboard + alerts (P1/P2/P3)
```

## What is inside

| Area | Where | What it shows |
|---|---|---|
| Web app | `frontend/` (React, Vite) | Login, order list, create and pay orders, error box with **request ID**, API calls logged to the browser console |
| REST API | `backend/` (Java 17, Spring Boot 3) | `/api/auth`, `/api/orders`, `/api/orders/{id}/pay`, consistent JSON errors, request-ID logging, health and metrics |
| Database | `db/init.sql` (PostgreSQL 16) | Schema, seed data with **deliberate data problems**, a **read-only support user** |
| Monitoring | `monitoring/` | Prometheus scraping, Grafana dashboard (uptime, error rate, p95 latency, DB pool, business checks), alert rules |
| Fault switches | `/api/admin/faults` | SLOW_ORDERS, PAYMENT_GATEWAY, SHORT_SESSION, DB_ERROR |
| Support docs | `support/` | SLA matrix, 5 runbooks, 4 incident reports, templates, restricted-access guide |
| SQL | `support/sql/validation_queries.sql` | Stuck orders, payment/order mismatches, duplicates, failures by error code |
| Scripts | `scripts/` | `health_check.sh`, `log_check.sh` (Bash triage), `log_analyzer.py` (summary + CSV export) |
| Practice data | `sample-logs/order-service.log` | A full day of logs containing 4 incidents to investigate |

## Run it

You need **Docker Desktop**.

```bash
git clone <this repo> && cd order-support-lab
docker compose up -d --build
./scripts/health_check.sh
```

| Service | URL | Login |
|---|---|---|
| Web app | http://localhost:3000 | `support` / `support123` |
| API health | http://localhost:8080/actuator/health | – |
| Grafana | http://localhost:3001 | `admin` / `admin` → dashboard *Order Service – L2 Support Overview* |
| Prometheus | http://localhost:9090 | – |
| PostgreSQL | localhost:5432, db `orders` | read-only: `support_readonly` / `readonly123` |

Stop everything with `docker compose down`. Add `-v` to also delete the database.

## Practise an incident

```bash
# 1. Break something
curl -X POST "http://localhost:8080/api/admin/faults/PAYMENT_GATEWAY?on=true"

# 2. Use the app: click "Pay" on a PENDING order -> error box with a request ID

# 3. Investigate like L2
./scripts/log_check.sh logs/order-service.log              # what is failing, since when?
./scripts/log_check.sh logs/order-service.log <requestId>  # follow one request
python3 scripts/log_analyzer.py logs/order-service.log     # incident windows + CSV
psql -h localhost -U support_readonly -d orders -f support/sql/validation_queries.sql
# Grafana: watch the error-rate panel turn red and the P2 alert fire

# 4. Fix it, then write the ticket / handover using support/templates/
curl -X POST "http://localhost:8080/api/admin/faults/PAYMENT_GATEWAY?on=false"
```

| Fault | Symptom to find | Runbook |
|---|---|---|
| `SLOW_ORDERS` | Order list takes 3.5 s, `slow_query` warnings, p95 alert | RB-02 |
| `PAYMENT_GATEWAY` | `/pay` returns 502, orders end up in PAYMENT_FAILED | RB-03 |
| `SHORT_SESSION` | Logged out after 30 s, 401 `token_expired` | RB-04 |
| `DB_ERROR` | Order details return 500, stack trace in the logs | RB-05 |

No Docker yet? You can still practise with the included day of logs:
```bash
./scripts/log_check.sh sample-logs/order-service.log
python3 scripts/log_analyzer.py sample-logs/order-service.log
```

## Log format

Every line carries the request ID, so one user complaint can be traced end to end:
```
2026-11-24 11:45:44.008 ERROR [05bee14a] orders - payment_failed order_id=214 provider=MockPay error=gateway_timeout timeout_ms=5000
2026-11-24 11:45:44.010 ERROR [05bee14a] http - http_request method=POST path=/api/orders/214/pay status=502 duration_ms=5010 user=priya
```
The same ID is returned in the `X-Request-Id` response header and shown on screen in error messages.

## API

| Method | Path | Notes |
|---|---|---|
| POST | `/api/auth/login` | `{"username","password"}` → `{"token"}` |
| GET | `/api/orders?status=PENDING` | Bearer token required |
| GET | `/api/orders/{id}` · `/api/orders/{id}/payments` | |
| POST | `/api/orders` | `{"customerName","product","quantity","amount"}` |
| POST | `/api/orders/{id}/pay` | 502 if the payment provider fails, 409 if already paid |
| PATCH | `/api/orders/{id}/status?value=SHIPPED` | |
| GET | `/actuator/health` · `/actuator/prometheus` | Health and metrics |

Error format (all errors):
```json
{"error":"PAYMENT_GATEWAY_ERROR","message":"Payment provider did not respond...","requestId":"05bee14a","timestamp":"..."}
```

## Development without Docker
```bash
# backend (needs Java 17+, Maven, and a Postgres on localhost:5432)
cd backend && mvn spring-boot:run
mvn test                      # API tests run on an in-memory H2 database

# frontend
cd frontend && npm install && npm run dev     # http://localhost:3000
```

## Repository map
```
backend/      Spring Boot API (controllers, request-ID filter, auth, error handling, fault switches, tests)
frontend/     React app + nginx config
db/           init.sql – schema, seed data, read-only role
monitoring/   prometheus.yml, alert rules, Grafana datasources/dashboard/alerts
support/      sla-priority-matrix.md, runbooks/, incidents/, templates/, sql/, restricted-access-troubleshooting.md
scripts/      health_check.sh, log_check.sh, log_analyzer.py
sample-logs/  one day of logs with 4 incidents for practice
```

> Lab project for learning. Users, passwords and the payment provider are fake, and the admin fault endpoint is intentionally unprotected. Do not deploy as-is.
